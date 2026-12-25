from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import permissions, schemas, security
from ..config import get_settings
from ..db import get_db
from ..models import Doctor, Patient, User

router = APIRouter(prefix="/auth", tags=["auth"])


def public(user: User, db: Session) -> dict:
    out = {"id": user.id, "email": user.email, "full_name": user.full_name, "role": user.role,
           "module_enabled": permissions.enabled(user.role)}
    if user.role == "doctor":
        out["approved"] = bool(db.scalar(select(Doctor.is_approved).where(Doctor.user_id == user.id)))
    return out


def set_session(response: Response, user: User) -> None:
    s = get_settings()
    response.set_cookie(security.COOKIE, security.make_token(user), max_age=s.session_minutes * 60,
                        httponly=True, samesite="lax", secure=s.cookie_secure, path="/")


@router.post("/register", status_code=201, dependencies=[Depends(security.rate_limit("register", 10, 600))])
def register(body: schemas.Register, request: Request, response: Response, db: Session = Depends(get_db)):
    if not body.accept_privacy:
        raise HTTPException(422, "You must accept the privacy notice to create an account")
    user = User(email=body.email.lower(), password_hash=security.hash_password(body.password),
                full_name=body.full_name.strip(), role=body.role)
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        raise HTTPException(409, "An account with this email already exists")
    if body.role == "patient":
        db.add(Patient(user_id=user.id))
    else:
        db.add(Doctor(user_id=user.id, specialization=body.specialization,
                      registration_no=body.registration_no))
    security.audit(db, user, "account.registered", "user", user.id, request)
    db.commit()
    set_session(response, user)
    return public(user, db)


@router.post("/login", dependencies=[Depends(security.rate_limit("login", 100, 300))])
def login(body: schemas.Login, request: Request, response: Response, db: Session = Depends(get_db)):
    attempts = security.check_login_limit(request, body.email)
    user = db.scalar(select(User).where(func.lower(User.email) == body.email.lower()))
    valid = security.verify_password(body.password, user.password_hash if user else security.DUMMY_HASH)
    if not user or not valid or not user.is_active:
        security.record_failed_login(attempts)
        security.audit(db, None, "login.failed", "user", user.id if user else None, request)
        db.commit()
        raise HTTPException(401, "Incorrect email or password")
    security.audit(db, user, "login.succeeded", "user", user.id, request)
    db.commit()
    set_session(response, user)
    return public(user, db)


@router.post("/logout")
def logout(response: Response, user: User = Depends(security.current_user), db: Session = Depends(get_db)):
    user.token_version += 1  # revokes every existing session for this account
    db.commit()
    response.delete_cookie(security.COOKIE, path="/")
    return {"ok": True}


def set_password(db: Session, user: User, password: str, action: str, request: Request) -> None:
    user.password_hash = security.hash_password(password)
    user.token_version += 1  # signs out every session and spends any reset code
    security.audit(db, user, action, "user", user.id, request)
    db.commit()


@router.post("/password")
def change_password(body: schemas.PasswordChange, request: Request, response: Response,
                    user: User = Depends(security.current_user), db: Session = Depends(get_db)):
    attempts = security.check_login_limit(request, user.email)  # guessing the current password is limited too
    if not security.verify_password(body.current_password, user.password_hash):
        security.record_failed_login(attempts)
        raise HTTPException(403, "The current password is not correct")
    set_password(db, user, body.password, "password.changed", request)
    set_session(response, user)  # this browser stays signed in
    return {"ok": True}


@router.post("/reset", dependencies=[Depends(security.rate_limit("reset", 10, 600))])
def reset_password(body: schemas.PasswordReset, request: Request, db: Session = Depends(get_db)):
    user = security.reset_code_user(db, body.code.strip())
    if not user:
        raise HTTPException(400, "This reset link has expired or was already used")
    set_password(db, user, body.password, "password.reset", request)
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(security.current_user), db: Session = Depends(get_db)):
    return public(user, db)

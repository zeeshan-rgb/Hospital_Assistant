import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError
from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import get_settings
from .db import get_db
from .models import AuditLog, Doctor, Patient, User
from .permissions import PERMISSIONS, enabled

COOKIE = "session"
_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    try:
        return _hasher.verify(hashed, password)
    except (Argon2Error, InvalidHashError):
        return False


DUMMY_HASH = _hasher.hash("timing-equaliser")


def make_token(user: User) -> str:
    s = get_settings()
    exp = datetime.now(timezone.utc) + timedelta(minutes=s.session_minutes)
    return jwt.encode({"sub": str(user.id), "ver": user.token_version, "exp": exp}, s.secret_key, "HS256")


def make_reset_code(user: User, minutes: int = 30) -> str:
    """Single use: setting a password raises token_version. A separate key, so it is never a session."""
    exp = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    claims = {"sub": str(user.id), "ver": user.token_version, "exp": exp}
    return jwt.encode(claims, get_settings().secret_key + ":password-reset", "HS256")


def reset_code_user(db: Session, code: str) -> User | None:
    try:
        claims = jwt.decode(code, get_settings().secret_key + ":password-reset", ["HS256"])
        user = db.get(User, int(claims["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        return None
    return user if user and user.is_active and user.token_version == claims.get("ver") else None


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    try:
        claims = jwt.decode(request.cookies.get(COOKIE, ""), get_settings().secret_key, ["HS256"])
        user = db.get(User, int(claims["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        user = None
    if not user or not user.is_active or user.token_version != claims["ver"]:
        raise HTTPException(401, "Please sign in")
    return user


def require(permission: str):
    roles = PERMISSIONS[permission]  # a misspelt permission fails at start-up, not at request time

    def dep(user: User = Depends(current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(403, "You do not have permission to do this")
        if not enabled(user.role):
            raise HTTPException(404, "This module is switched off")
        return user
    return dep


def current_patient(user: User = Depends(require("patient.self")), db: Session = Depends(get_db)) -> Patient:
    return db.scalars(select(Patient).where(Patient.user_id == user.id)).one()


def current_doctor(user: User = Depends(require("doctor.clinical")), db: Session = Depends(get_db)) -> Doctor:
    doctor = db.scalars(select(Doctor).where(Doctor.user_id == user.id)).one()
    if not doctor.is_approved:
        raise HTTPException(403, "Your doctor account is waiting for administrator approval")
    return doctor


def client_ip(request: Request) -> str:
    if get_settings().trust_proxy and (forwarded := request.headers.get("x-forwarded-for")):
        return forwarded.split(",")[-1].strip()[:45]  # the entry our proxy appended
    return request.client.host if request.client else ""


def audit(db: Session, actor: User | None, action: str, entity: str = "", entity_id: int | None = None,
          request: Request | None = None) -> None:
    """Adds to the caller's transaction. Never store clinical content here."""
    ip = client_ip(request) if request else ""
    db.add(AuditLog(actor_id=actor.id if actor else None, action=action, entity=entity,
                    entity_id=entity_id, ip=ip))


_hits: dict[str, deque] = defaultdict(deque)


def _window(key: str, seconds: int) -> deque:
    q, oldest = _hits[key], time.monotonic() - seconds
    while q and q[0] <= oldest:
        q.popleft()
    return q


def _too_many() -> HTTPException:
    return HTTPException(429, "Too many requests. Please wait and try again.")


def caller(request: Request) -> str:
    """The signed-in account when there is one, so users behind one proxy do not share a limit."""
    try:
        claims = jwt.decode(request.cookies.get(COOKIE, ""), get_settings().secret_key, ["HS256"])
        return f"user-{claims['sub']}"
    except (jwt.PyJWTError, KeyError):
        return client_ip(request)


def rate_limit(name: str, limit: int, seconds: int, per_user: bool = False):
    """Per-process sliding window; a multi-process deployment needs a shared store."""
    def dep(request: Request):
        q = _window(f"{name}:{caller(request) if per_user else client_ip(request)}", seconds)
        if len(q) >= limit:
            raise _too_many()
        q.append(time.monotonic())
    return dep


FAILED_LOGINS, LOGIN_WINDOW = 10, 300


def check_login_limit(request: Request, email: str) -> str:
    """Only failures count, per address and account, so ordinary sign-ins never lock anyone out.
    Returns the key to pass to record_failed_login."""
    key = f"login-failed:{client_ip(request)}:{email.lower()}"
    if len(_window(key, LOGIN_WINDOW)) >= FAILED_LOGINS:
        raise _too_many()
    return key


def record_failed_login(key: str) -> None:
    _hits[key].append(time.monotonic())


def reset_rate_limits() -> None:
    _hits.clear()

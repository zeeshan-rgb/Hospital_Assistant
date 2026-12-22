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


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    try:
        claims = jwt.decode(request.cookies.get(COOKIE, ""), get_settings().secret_key, ["HS256"])
        user = db.get(User, int(claims["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        user = None
    if not user or not user.is_active or user.token_version != claims["ver"]:
        raise HTTPException(401, "Please sign in")
    return user


def require_role(*roles: str):
    def dep(user: User = Depends(current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(403, "You do not have permission to do this")
        return user
    return dep


def current_patient(user: User = Depends(require_role("patient")), db: Session = Depends(get_db)) -> Patient:
    return db.scalars(select(Patient).where(Patient.user_id == user.id)).one()


def current_doctor(user: User = Depends(require_role("doctor")), db: Session = Depends(get_db)) -> Doctor:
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


def rate_limit(name: str, limit: int, seconds: int):
    """Per-process sliding window; a multi-process deployment needs a shared store."""
    def dep(request: Request):
        key = f"{name}:{client_ip(request)}"
        q, t = _hits[key], time.monotonic()
        while q and q[0] <= t - seconds:
            q.popleft()
        if len(q) >= limit:
            raise HTTPException(429, "Too many requests. Please wait and try again.")
        q.append(t)
    return dep


def reset_rate_limits() -> None:
    _hits.clear()

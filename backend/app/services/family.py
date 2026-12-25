"""Caregiver access. A grant is checked on every request, so expiry and withdrawal act at once."""
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import CareGrant, User


def active(*where):
    return select(CareGrant).where(CareGrant.revoked_at.is_(None),
                                   CareGrant.expires_at > datetime.now(timezone.utc), *where)


def grants(db: Session, patient_id: int) -> list[dict]:
    """Everything this patient has ever granted, newest first."""
    now = datetime.now(timezone.utc)
    rows = db.execute(select(CareGrant, User.full_name, User.email).join(User, User.id == CareGrant.caregiver_id)
                      .where(CareGrant.patient_id == patient_id).order_by(CareGrant.id.desc()))
    return [{"id": g.id, "name": name, "email": email, "scopes": g.scopes, "expires_at": g.expires_at,
             "active": g.revoked_at is None and g.expires_at > now} for g, name, email in rows]

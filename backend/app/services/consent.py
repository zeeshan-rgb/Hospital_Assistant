from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Consent


def has_consent(db: Session, doctor_id: int, patient_id: int, purpose: str) -> bool:
    return db.scalar(select(Consent.id).where(
        Consent.doctor_id == doctor_id, Consent.patient_id == patient_id, Consent.purpose == purpose,
        Consent.revoked_at.is_(None)).limit(1)) is not None

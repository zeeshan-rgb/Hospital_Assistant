"""Deletes old conversations and audit entries. Nothing runs by itself: a person runs scripts/retention.py.

Appointments, consultations, prescriptions and reports are never removed here; how long a hospital must
keep clinical records is a legal question this project does not answer.
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from ..models import AIMessage, AISession, AuditLog


def purge(db: Session, conversation_days: int | None, audit_days: int | None, apply: bool = False) -> dict:
    """Returns how many rows are past their age; deletes them only when `apply` is true."""
    now = datetime.now(timezone.utc)
    found = {"conversations": 0, "audit_entries": 0}
    if conversation_days is not None:
        # age is counted from the last message, so a conversation still in use is kept
        last = select(func.max(AIMessage.created_at)).where(AIMessage.session_id == AISession.id).scalar_subquery()
        old = func.coalesce(last, AISession.created_at) < now - timedelta(days=conversation_days)
        ids = db.scalars(select(AISession.id).where(old)).all()
        found["conversations"] = len(ids)
        if apply and ids:
            db.execute(delete(AIMessage).where(AIMessage.session_id.in_(ids)))
            db.execute(delete(AISession).where(AISession.id.in_(ids)))
    if audit_days is not None:
        old = AuditLog.created_at < now - timedelta(days=audit_days)
        found["audit_entries"] = db.scalar(select(func.count()).select_from(AuditLog).where(old))
        if apply:
            db.execute(delete(AuditLog).where(old))
    if apply:
        db.commit()
    return found

"""The stages of a hospital visit, queue tokens and check-in codes.

A visit only moves along TRANSITIONS, and each move names the permission it needs. The queue is in token
order, which is arrival order: nothing here ranks patients by how ill they are.
"""
import hashlib
import hmac
from datetime import date, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import func, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import Appointment, Doctor, Observation, User, Visit, VisitEvent
from ..permissions import PERMISSIONS, enabled
from .appointments import notify, tz

OPEN = ("checked_in", "intake", "waiting", "consultation")
TRANSITIONS: dict[str, dict[str, str]] = {
    "checked_in": {"intake": "nursing.intake", "left": "reception.manage"},
    "intake": {"waiting": "nursing.intake", "left": "reception.manage"},
    "waiting": {"consultation": "doctor.clinical", "left": "reception.manage"},
    "consultation": {"done": "doctor.clinical", "waiting": "doctor.clinical"},
}
MEASURES = ("systolic", "diastolic", "pulse", "temperature_c", "spo2", "weight_kg", "height_cm")


def label(visit: Visit) -> str:
    return f"{''.join(word[0] for word in visit.department.name.split()).upper()}-{visit.token:03d}"


def today_date() -> date:
    return datetime.now(tz()).date()


def today(db: Session) -> list[Visit]:
    return list(db.scalars(select(Visit).where(Visit.day == today_date())
                           .order_by(Visit.department_id, Visit.token)).unique())


def of_appointment(db: Session, appointment_id: int) -> Visit | None:
    return db.scalars(select(Visit).where(Visit.appointment_id == appointment_id)).unique().one_or_none()


def _record(db: Session, visit: Visit, before: str, actor: User) -> None:
    db.add(VisitEvent(visit_id=visit.id, from_stage=before, to_stage=visit.stage, actor_id=actor.id))


def move(db: Session, visit: Visit, to: str, actor: User) -> None:
    before = visit.stage
    permission = TRANSITIONS.get(before, {}).get(to)
    if not permission:
        raise HTTPException(409, f"A visit that is {before.replace('_', ' ')} cannot move to {to.replace('_', ' ')}")
    if actor.role not in PERMISSIONS[permission]:
        raise HTTPException(403, "You do not have permission to do this")
    # changes the row only if nobody else has moved it since it was read
    changed = db.execute(update(Visit).where(Visit.id == visit.id, Visit.stage == before).values(stage=to))
    if not changed.rowcount:
        raise HTTPException(409, "Someone else has just moved this visit. Please refresh.")
    db.refresh(visit)
    _record(db, visit, before, actor)


def close(db: Session, visit: Visit, actor: User) -> None:
    """The consultation is on record, so the visit is over whatever stage the queue had reached."""
    if visit.stage in OPEN:
        before, visit.stage = visit.stage, "done"
        _record(db, visit, before, actor)


def check_in(db: Session, appointment: Appointment, actor: User) -> Visit:
    if appointment.status != "booked":
        raise HTTPException(409, "This appointment is already closed")
    day = appointment.starts_at.astimezone(tz()).date()
    if day != today_date():
        raise HTTPException(409, "Check-in opens on the day of the appointment")
    department_id = appointment.doctor.department_id
    if not department_id:
        raise HTTPException(409, "This doctor has no department yet, so there is no queue to join")
    # one check-in at a time per queue until commit, so two desks cannot hand out the same token
    db.execute(text("select pg_advisory_xact_lock(hashtext(:key))"), {"key": f"token:{day}:{department_id}"})
    if of_appointment(db, appointment.id):
        raise HTTPException(409, "Already checked in")
    token = db.scalar(select(func.coalesce(func.max(Visit.token), 0))
                      .where(Visit.day == day, Visit.department_id == department_id)) + 1
    visit = Visit(appointment_id=appointment.id, department_id=department_id, day=day, token=token,
                  stage="checked_in" if enabled("nurse") else "waiting")
    db.add(visit)
    db.flush()
    db.refresh(visit)
    _record(db, visit, "", actor)
    notify(db, appointment.patient.user_id, f"You are checked in. Your token is {label(visit)}.")
    return visit


def walk_in(db: Session, patient_id: int, doctor: Doctor) -> Appointment:
    """A record of the encounter, at the first time from now that neither side already has booked."""
    start = datetime.now(tz()).replace(second=0, microsecond=0)
    for _ in range(30):
        appointment = Appointment(patient_id=patient_id, doctor_id=doctor.id, starts_at=start,
                                  ends_at=start + timedelta(minutes=20), reason="Walk-in")
        try:
            with db.begin_nested():
                db.add(appointment)
        except IntegrityError:
            start += timedelta(minutes=20)
            continue
        if start.date() != today_date():
            break
        db.refresh(appointment)
        return appointment
    raise HTTPException(409, "There is no time left with this doctor today")


def check_in_code(appointment: Appointment) -> str:
    """Short enough to type, and what the QR code holds. Good only on the day of the appointment."""
    day = appointment.starts_at.astimezone(tz()).date()
    digest = hmac.new(f"{get_settings().secret_key}:check-in".encode(), f"{appointment.id}:{day}".encode(),
                      hashlib.sha256).hexdigest()[:8]
    return f"{appointment.id}-{digest}"


def by_code(db: Session, code: str) -> Appointment:
    number = code.strip().lower().split("-")[0]
    appointment = db.get(Appointment, int(number)) if number.isdecimal() and len(number) < 10 else None
    if not appointment or not hmac.compare_digest(check_in_code(appointment).encode(), code.strip().lower().encode()):
        raise HTTPException(404, "That check-in code is not valid")
    return appointment


def observations(db: Session, visit_id: int) -> list[dict]:
    """Every entry, newest first. A replaced entry stays, marked as replaced."""
    rows = db.scalars(select(Observation).where(Observation.visit_id == visit_id)
                      .order_by(Observation.id.desc())).unique().all()
    replaced = {o.replaces_id for o in rows}
    return [{"id": o.id, **{name: getattr(o, name) for name in MEASURES}, "note": o.note,
             "author": o.author.full_name if o.author else "removed account", "at": o.created_at,
             "replaces_id": o.replaces_id, "replaced": o.id in replaced} for o in rows]

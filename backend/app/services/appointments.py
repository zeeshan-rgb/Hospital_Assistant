from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import Appointment, Availability, Doctor, Notification

MAX_DAYS_AHEAD = 90


def tz() -> ZoneInfo:
    return ZoneInfo(get_settings().hospital_timezone)


def day_slots(db: Session, doctor_id: int, day: date) -> list[tuple[datetime, datetime]]:
    """Bookable (start, end) pairs for one hospital-local day."""
    now = datetime.now(timezone.utc)
    if not (now.astimezone(tz()).date() <= day <= now.astimezone(tz()).date() + timedelta(days=MAX_DAYS_AHEAD)):
        return []
    windows = db.scalars(select(Availability).where(Availability.doctor_id == doctor_id,
                                                    Availability.weekday == day.weekday())).all()
    day_start = datetime.combine(day, datetime.min.time(), tz())
    taken = db.execute(select(Appointment.starts_at, Appointment.ends_at).where(
        Appointment.doctor_id == doctor_id, Appointment.status != "cancelled",
        Appointment.starts_at < day_start + timedelta(days=1), Appointment.ends_at > day_start)).all()
    slots = []
    for w in windows:
        start = datetime.combine(day, w.start_time, tz())
        end = datetime.combine(day, w.end_time, tz())
        step = timedelta(minutes=w.slot_minutes)
        while start + step <= end:
            if start > now and not any(start < e and start + step > s for s, e in taken):
                slots.append((start, start + step))
            start += step
    return sorted(set(slots))


def find_slot(db: Session, doctor_id: int, starts_at: datetime) -> tuple[datetime, datetime]:
    if starts_at.tzinfo is None:
        raise HTTPException(422, "Include a time zone in the appointment time")
    doctor = db.get(Doctor, doctor_id)
    if not doctor or not doctor.is_approved or not doctor.user.is_active:
        raise HTTPException(404, "Doctor not found")
    for slot in day_slots(db, doctor_id, starts_at.astimezone(tz()).date()):
        if slot[0] == starts_at:
            return slot
    raise HTTPException(409, "That time is not available. Please choose another slot.")


def commit_booking(db: Session) -> None:
    """The database has the final word when two requests race for a slot."""
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", "") or ""
        if constraint == "ex_patient_overlap":
            raise HTTPException(409, "You already have an appointment at that time")
        if constraint == "ex_doctor_overlap":
            raise HTTPException(409, "That slot was just taken. Please choose another.")
        raise


def describe(starts_at: datetime) -> str:
    return starts_at.astimezone(tz()).strftime("%d %b %Y at %I:%M %p")


def notify(db: Session, user_id: int, message: str) -> None:
    db.add(Notification(user_id=user_id, message=message[:300]))

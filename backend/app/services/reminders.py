"""In-app reminders for appointments in the next day. Sent once each; there is no e-mail or SMS service."""
import logging
import threading
from datetime import datetime, timedelta, timezone

from sqlalchemy import update
from sqlalchemy.orm import Session

from ..db import get_sessionmaker
from ..models import Appointment
from .appointments import describe, notify

log = logging.getLogger(__name__)


def send_due(db: Session) -> int:
    now = datetime.now(timezone.utc)
    due = db.scalars(update(Appointment).where(
        Appointment.status == "booked", Appointment.reminded_at.is_(None), Appointment.starts_at > now,
        Appointment.starts_at <= now + timedelta(hours=24)).values(reminded_at=now).returning(Appointment.id)).all()
    for appointment_id in due:
        appt = db.get(Appointment, appointment_id)
        notify(db, appt.patient.user_id,
               f"Reminder: your appointment with {appt.doctor.user.full_name} is on {describe(appt.starts_at)}")
    db.commit()
    return len(due)


def run(stop: threading.Event, every: int = 600) -> None:
    while True:
        try:
            with get_sessionmaker()() as db:
                send_due(db)
        except Exception:  # a database that is briefly away must not end the loop
            log.warning("Reminders could not be sent", exc_info=True)
        if stop.wait(every):
            return

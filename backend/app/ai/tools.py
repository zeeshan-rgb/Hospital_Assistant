"""The assistant's tools.

Which tool runs is decided by fixed patterns, not by a model, and every tool reads only the signed-in
patient's own data. No tool changes anything: booking and cancelling are proposals that the patient
confirms, and the confirmation goes through the ordinary appointment endpoints and their checks.
"""
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Appointment, Department, Doctor, MedicalRecord, Patient, User
from ..services.appointments import MAX_DAYS_AHEAD, day_slots, tz

SHOW = r"\b(show|list|see|view|check|open|what are|what'?s|what is|when is|when are|do i have|have i got)\b"


@dataclass
class Tool:
    name: str
    description: str
    patterns: list[str]
    run: Callable[[Session, Patient, str], dict]


def _upcoming(db: Session, patient: Patient) -> list[Appointment]:
    return list(db.scalars(select(Appointment).where(
        Appointment.patient_id == patient.id, Appointment.status == "booked",
        Appointment.ends_at > datetime.now(tz())).order_by(Appointment.starts_at).limit(5)).unique())


def appointments(db: Session, patient: Patient, _: str) -> dict:
    rows = _upcoming(db, patient)
    items = [{"title": a.doctor.user.full_name, "detail": a.doctor.department.name,
              "starts_at": a.starts_at.isoformat(), "href": "/patient/appointments", "cancel_id": a.id} for a in rows]
    return {"text": "Your upcoming appointments:" if rows else "You have no upcoming appointments.", "items": items}


def book(db: Session, patient: Patient, question: str) -> dict:
    """Proposes real free times. Nothing is booked here."""
    asked = question.lower()
    doctors = list(db.scalars(select(Doctor).join(Doctor.user).where(Doctor.is_approved, User.is_active)
                              .order_by(User.full_name)).unique())
    # the first letters, so that "cardiologist" finds Cardiology and "pediatrician" finds Pediatrics
    departments = [d.name for d in db.scalars(select(Department)) if d.name.lower()[:6] in asked]
    named = [d for d in doctors if d.user.full_name.split()[-1].lower() in asked]
    chosen = named or [d for d in doctors if d.department.name in departments] or doctors
    today = datetime.now(tz()).date()
    proposals = []
    for doctor in chosen[:3]:
        slots: list[str] = []
        for offset in range(MAX_DAYS_AHEAD):
            slots += [s.isoformat() for s, _ in day_slots(db, doctor.id, today + timedelta(days=offset))]
            if len(slots) >= 4:
                break
        if slots:
            proposals.append({"doctor_id": doctor.id, "doctor": doctor.user.full_name,
                              "department": doctor.department.name, "slots": slots[:4]})
    text = ("Choose a time below. Nothing is booked until you confirm it." if proposals
            else "I found no free times. Please try the Appointments page.")
    return {"text": text, "proposals": proposals}


def reports(db: Session, patient: Patient, _: str) -> dict:
    rows = db.scalars(select(MedicalRecord).where(MedicalRecord.patient_id == patient.id)
                      .order_by(MedicalRecord.id.desc()).limit(5))
    items = [{"title": r.title, "detail": f"{len(r.extracted.get('tests', []))} values read",
              "starts_at": r.uploaded_at.isoformat(), "href": f"/patient/records/{r.id}"} for r in rows]
    text = ("Your latest reports. I don't judge whether a result is normal; your doctor does that."
            if items else "You have not uploaded any reports.")
    return {"text": text, "items": items}


def medicines(db: Session, patient: Patient, _: str) -> dict:
    from ..api.patient import reminders  # the one definition of "current prescriptions"

    items = [{"title": f"{r['medication']} {r['dosage']}", "detail": f"at {r['time']}, until {r['until']}. "
              f"{r['instructions']}".strip(), "href": "/patient"} for r in reminders(patient, db)]
    text = ("Reminders from your doctor's prescriptions for today:" if items
            else "No current prescriptions are recorded for you here.")
    return {"text": text, "items": items}


# Order matters: the first tool whose pattern matches is used.
TOOLS = [
    Tool("medicines", "Show your current prescriptions",
         [SHOW + r".{0,20}\bmy\b.{0,15}\b(medicines?|medications?|prescriptions?|reminders?)\b",
          "मेरी दवाइयाँ", "నా మందు(లు|ల)"],
         medicines),
    Tool("reports", "List your uploaded reports",
         [SHOW + r".{0,20}\bmy\b.{0,15}\b(reports?|results?|lab tests?)\b", "मेरी रिपोर्ट",
          "నా (పరీక్ష )?(రిపోర్ట|ఫలిత)"], reports),
    Tool("appointments", "Show or cancel your upcoming appointments",
         [SHOW + r".{0,20}\b(my|any)\b.{0,15}\b(appointments?|bookings?|visits?)\b",
          r"\b(cancel|reschedule|move)\b.{0,20}\b(appointment|booking|visit)\b",
          r"\bmy (next|upcoming) (appointment|visit)\b", "मेरी (अगली )?(अपॉइंटमेंट|मुलाक़ात|मुलाकात)",
          "నా అపాయింట్"], appointments),
    Tool("book", "Find free times and book after you confirm",
         [r"\b(book|schedule|make|need|want|get|fix|arrange)\b.{0,30}\b(appointment|slot)\b",
          r"\b(arrange|set up)\b.{0,15}\bvisit\b",
          r"\b(find|see|consult|book|meet)\b.{0,20}\b(doctor|dr\.?|physician|specialist|cardiologist|dermatologist)\b",
          "अपॉइंटमेंट.{0,12}(बुक|चाहिए)", "అపాయింట్.{0,20}(బుక్|కావాలి)"], book),
]


def match(question: str) -> str | None:
    lowered = question.lower().replace("’", "'")
    return next((t.name for t in TOOLS if any(re.search(p, lowered) for p in t.patterns)), None)


def run(db: Session, patient: Patient, question: str) -> dict | None:
    """For evaluation and tests. The application runs tools through agents.call."""
    name = match(question)
    if not name:
        return None
    tool = next(t for t in TOOLS if t.name == name)
    return {**tool.run(db, patient, question.lower()), "tool": name}

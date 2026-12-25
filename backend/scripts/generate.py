"""Builds a synthetic hospital in its own database:  python -m scripts.generate [--seed 1] [--scenario busy]

Everyone in it is invented: addresses end in @synthetic.example.com and names say "(synthetic)".
Every run empties the `hospital_synthetic` database and fills it again, so running it is also the reset.
The demo database `hospital` is never touched. Stop the app first, then start it with
`python backend/run.py --synthetic`.
"""
import argparse
import os
import random
import secrets
from datetime import date, datetime, time, timedelta

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from .devdb import start

DATABASE = "hospital_synthetic"
DOMAIN = "synthetic.example.com"
FIRST = ["Aarav", "Ananya", "Farhan", "Fatima", "Harsha", "Ishita", "Kiran", "Lakshmi", "Manoj", "Meera", "Nikhil",
         "Priya", "Rahul", "Sana", "Suresh", "Divya", "Imtiaz", "Kavya", "Ravi", "Zoya"]
LAST = ["Ahmed", "Chowdary", "Iyer", "Khan", "Kumar", "Naidu", "Nair", "Patel", "Rao", "Reddy", "Sharma", "Singh"]
REASONS = ["Routine check", "Follow-up visit", "Report discussion", "General consultation", "Annual review"]
DOCTORS = [("General Medicine", "General Physician"), ("General Medicine", "General Physician"),
           ("Cardiology", "Cardiologist"), ("Paediatrics", "Paediatrician")]
# share of each doctor's slots that get a booking, and share of bookings that are cancelled
SCENARIOS = {"normal": (0.45, 0.10), "busy": (0.85, 0.08), "cancellations": (0.60, 0.35)}
PAST_DAYS, AHEAD_DAYS = 30, 14
SLOT = timedelta(minutes=20)


def generate(db: Session, seed: int = 1, patients: int = 60, scenario: str = "normal",
             today: date | None = None) -> dict:
    """Adds to a seeded database. The same seed, size, scenario and date give the same hospital."""
    from app.models import Appointment, Availability, Consultation, Department, Doctor, Patient, User
    from app.services.appointments import tz

    from .seed import demo_hash

    rng = random.Random(f"{seed}-{scenario}")
    fill, cancel_rate = SCENARIOS[scenario]
    today = today or datetime.now(tz()).date()

    def person(kind: str, number: int, role: str, title: str = "") -> User:
        name = f"{title}{rng.choice(FIRST)} {rng.choice(LAST)} (synthetic)"
        user = User(email=f"{kind}{number:03d}@{DOMAIN}", full_name=name, role=role, password_hash=demo_hash())
        db.add(user)
        db.flush()
        return user

    departments = {d.name: d for d in db.scalars(select(Department))}
    for number, (department, specialization) in enumerate(DOCTORS, start=1):
        doctor = Doctor(user_id=person("doctor", number, "doctor", "Dr. ").id,
                        department_id=departments[department].id, specialization=specialization,
                        registration_no="SYNTHETIC", is_approved=True)
        db.add(doctor)
        db.flush()
        db.add_all(Availability(doctor_id=doctor.id, weekday=d, start_time=time(9), end_time=time(13),
                                slot_minutes=20) for d in range(6))
    people = []
    for number in range(1, patients + 1):
        born = date(1945, 1, 1) + timedelta(days=rng.randrange(365 * 70))
        row = Patient(user_id=person("patient", number, "patient").id, date_of_birth=born,
                      gender=rng.choice(["female", "male"]), preferred_language=rng.choice(["en", "en", "hi", "te"]))
        db.add(row)
        people.append(row)
    db.flush()

    # every approved doctor, the demo ones too, so that no schedule is left looking empty
    doctors = list(db.scalars(select(Doctor).join(Doctor.user).where(Doctor.is_approved)
                              .order_by(User.email)).unique())
    counts = {"doctors": len(doctors), "patients": len(people), "completed": 0, "booked": 0, "cancelled": 0}
    for offset in range(-PAST_DAYS, AHEAD_DAYS + 1):
        day = today + timedelta(days=offset)
        if day.weekday() == 6:  # the doctors do not work on Sunday
            continue
        for index in range(12):  # 09:00 to 13:00
            starts = datetime.combine(day, time(9), tz()) + index * SLOT
            wanted = [d for d in doctors if rng.random() < fill]
            # sampled without repeats, so nobody is in two rooms at once
            for doctor, patient in zip(wanted, rng.sample(people, min(len(wanted), len(people))), strict=False):
                status = "cancelled" if rng.random() < cancel_rate else "completed" if offset < 0 else "booked"
                appointment = Appointment(
                    patient_id=patient.id, doctor_id=doctor.id, starts_at=starts, ends_at=starts + SLOT,
                    status=status, reason=f"Synthetic: {rng.choice(REASONS).lower()}",
                    created_at=starts - timedelta(days=rng.randint(1, 10)))
                db.add(appointment)
                counts[status] += 1
                if status == "completed":
                    db.flush()
                    db.add(Consultation(appointment_id=appointment.id, notes="Synthetic consultation note.",
                                        patient_summary="Synthetic visit summary."))
    db.commit()
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--patients", type=int, default=60, choices=range(10, 1000), metavar="10-999")
    parser.add_argument("--scenario", choices=SCENARIOS, default="normal")
    parser.add_argument("--date", type=date.fromisoformat, help="the hospital's 'today' (YYYY-MM-DD)")
    args = parser.parse_args()

    # set unconditionally: this script empties its database, so it must never be pointed elsewhere
    os.environ["DATABASE_URL"] = start(DATABASE)
    os.environ.setdefault("SECRET_KEY", secrets.token_urlsafe(48))

    from alembic.config import Config

    from alembic import command
    from app.db import get_engine, get_sessionmaker

    from . import seed

    os.chdir(seed.ROOT / "backend")
    with get_engine().begin() as connection:
        connection.execute(text("set lock_timeout = '10s'; drop schema public cascade; create schema public"))
    command.upgrade(Config("alembic.ini"), "head")
    seed.run()
    with get_sessionmaker()() as db:
        counts = generate(db, args.seed, args.patients, args.scenario, args.date)
    print(f"{DATABASE} rebuilt (seed {args.seed}, {args.scenario}): {counts}")


if __name__ == "__main__":
    main()

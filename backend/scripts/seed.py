"""Synthetic demonstration data. Every person here is invented. Never run against real data."""
from datetime import date, time, timedelta
from functools import cache
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.ingest import ingest_folder
from app.ai.semantic import embed_missing
from app.db import get_sessionmaker
from app.models import Availability, Batch, Bed, Department, Doctor, Medicine, Patient, User, Ward
from app.security import hash_password

STAFF = [("reception@demo.example.com", "Demo Receptionist", "receptionist"),
         ("nurse@demo.example.com", "Demo Nurse", "nurse"),
         ("lab@demo.example.com", "Demo Lab Technician", "lab_technician"),
         ("pharmacy@demo.example.com", "Demo Pharmacist", "pharmacist"),
         ("billing@demo.example.com", "Demo Billing Officer", "billing_officer"),
         ("operations@demo.example.com", "Demo Operations Manager", "operations_manager"),
         ("caregiver@demo.example.com", "Demo Caregiver", "caregiver")]
ROOT = Path(__file__).resolve().parents[2]
DEMO_PASSWORD = "Demo-Pass-2026!"  # synthetic accounts only
SAMPLE_ROWS = [("Haemoglobin", "13.4", "g/dL", "13.0 - 17.0"), ("Total WBC Count", "7200", "cells/cumm", "4000 - 11000"),
               ("Platelet Count", "250000", "/cumm", "150000 - 410000"), ("Fasting Glucose", "96", "mg/dL", "70 - 100"),
               ("HbA1c", "5.4", "%", "< 5.7"), ("Serum Creatinine", "0.9", "mg/dL", "0.7 - 1.3")]


def sample_report(path: Path) -> None:
    if path.exists():  # keeps the committed copy unchanged between starts
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(path), pagesize=A4)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(60, 790, "SYNTHETIC LABORATORY REPORT - FOR DEMONSTRATION ONLY")
    c.setFont("Helvetica", 11)
    c.drawString(60, 765, "Patient: Demo Patient")
    c.drawString(60, 748, "Report Date: 20-12-2026")
    for y, row in [(715, ("Test", "Result", "Unit", "Reference Range"))] + [(695 - 20 * i, r) for i, r in enumerate(SAMPLE_ROWS)]:
        for x, cell in zip((60, 250, 330, 430), row, strict=True):
            c.drawString(x, y, cell)
    c.save()


@cache
def demo_hash() -> str:
    return hash_password(DEMO_PASSWORD)  # hashing is slow on purpose; once per process is enough


def add_staff(db: Session) -> None:
    """Adds any missing staff account, so that an older demo database gets them too."""
    have = set(db.scalars(select(User.email)))
    db.add_all(User(email=email, full_name=name, role=role, password_hash=demo_hash())
               for email, name, role in STAFF if email not in have)
    db.commit()


def add_stock(db: Session) -> None:
    """Invented pharmacy stock, including one expired batch so the refusal can be shown."""
    if db.scalar(select(Medicine.id).limit(1)):
        return
    today = date.today()
    for name, unit, batch, days, quantity in [
            ("Paracetamol 500 mg", "tablet", "PC-01", 365, 500), ("Cetirizine 10 mg", "tablet", "CZ-01", -30, 100),
            ("Cetirizine 10 mg", "tablet", "CZ-02", 400, 200), ("Oral rehydration salts", "sachet", "OR-01", 20, 40)]:
        medicine = db.scalar(select(Medicine).where(Medicine.name == name))
        if not medicine:
            medicine = Medicine(name=name, unit=unit)
            db.add(medicine)
            db.flush()
        db.add(Batch(medicine_id=medicine.id, batch_no=batch, expires_on=today + timedelta(days=days),
                     quantity=quantity))
    db.commit()


def add_wards(db: Session) -> None:
    if db.scalar(select(Ward.id).limit(1)):
        return
    for name, prefix, rate, count in [("General ward", "G", 1500, 6), ("Cardiac ward", "C", 4000, 3)]:
        ward = Ward(name=name, daily_rate=rate)
        db.add(ward)
        db.flush()
        db.add_all(Bed(ward_id=ward.id, label=f"{prefix}-{i}") for i in range(1, count + 1))
    db.commit()


def run() -> None:
    sample_report(ROOT / "data" / "synthetic_seed_data" / "sample_lab_report.pdf")
    with get_sessionmaker()() as db:
        ingest_folder(db, ROOT / "knowledge_base" / "documents")
        add_staff(db)
        add_stock(db)
        add_wards(db)
        embed_missing(db)
        if db.scalar(select(User.id).where(User.email == "admin@demo.example.com")):
            return
        departments = [Department(name=n, description=d) for n, d in
                       [("General Medicine", "Adult general health"), ("Cardiology", "Heart and circulation"),
                        ("Paediatrics", "Children's health")]]
        db.add_all(departments)

        def user(email, name, role):
            u = User(email=email, full_name=name, role=role, password_hash=demo_hash())
            db.add(u)
            db.flush()
            return u

        user("admin@demo.example.com", "Demo Admin", "admin")
        for email, name, dept, spec in [("asha@demo.example.com", "Dr. Asha Rao", departments[0], "General Physician"),
                                        ("imran@demo.example.com", "Dr. Imran Ali", departments[1], "Cardiologist")]:
            doctor = Doctor(user_id=user(email, name, "doctor").id, department_id=dept.id, specialization=spec,
                            registration_no="DEMO-0000", is_approved=True)
            db.add(doctor)
            db.flush()
            db.add_all(Availability(doctor_id=doctor.id, weekday=d, start_time=time(9), end_time=time(13),
                                    slot_minutes=20) for d in range(6))
        db.add(Patient(user_id=user("patient@demo.example.com", "Demo Patient", "patient").id,
                       date_of_birth=date(1995, 4, 12), gender="female", preferred_language="en"))
        db.commit()


if __name__ == "__main__":
    run()

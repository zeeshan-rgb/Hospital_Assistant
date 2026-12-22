"""Synthetic demonstration data. Every person here is invented. Never run against real data."""
from datetime import date, time
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from sqlalchemy import select

from app.ai.ingest import ingest_folder
from app.db import get_sessionmaker
from app.models import Availability, Department, Doctor, Patient, User
from app.security import hash_password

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


def run() -> None:
    sample_report(ROOT / "data" / "synthetic_seed_data" / "sample_lab_report.pdf")
    with get_sessionmaker()() as db:
        ingest_folder(db, ROOT / "knowledge_base" / "documents")
        if db.scalar(select(User.id).where(User.email == "admin@demo.example.com")):
            return
        departments = [Department(name=n, description=d) for n, d in
                       [("General Medicine", "Adult general health"), ("Cardiology", "Heart and circulation"),
                        ("Paediatrics", "Children's health")]]
        db.add_all(departments)

        def user(email, name, role):
            u = User(email=email, full_name=name, role=role, password_hash=hash_password(DEMO_PASSWORD))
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

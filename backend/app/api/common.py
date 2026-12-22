"""Serialisers and access rules shared by several routers."""
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Appointment, Consent, Consultation, Doctor, MedicalRecord


def doctor_out(d: Doctor) -> dict:
    return {"id": d.id, "name": d.user.full_name, "specialization": d.specialization, "bio": d.bio,
            "department_id": d.department_id, "department": d.department.name if d.department else None}


def appointment_out(a: Appointment) -> dict:
    return {"id": a.id, "starts_at": a.starts_at, "ends_at": a.ends_at, "status": a.status,
            "reason": a.reason, "doctor_id": a.doctor_id, "doctor": a.doctor.user.full_name,
            "patient_id": a.patient_id, "patient": a.patient.user.full_name}


def consultation_out(c: Consultation, include_notes: bool) -> dict:
    out = {"id": c.id, "appointment_id": c.appointment_id, "date": c.appointment.starts_at,
           "doctor": c.appointment.doctor.user.full_name, "patient_summary": c.patient_summary,
           "prescriptions": [{"id": p.id, "medication": p.medication, "dosage": p.dosage,
                              "instructions": p.instructions, "start_date": p.start_date,
                              "end_date": p.end_date, "times": [r.time_of_day for r in p.reminders]}
                             for p in c.prescriptions]}
    if include_notes:
        out["notes"] = c.notes
    return out


def record_out(r: MedicalRecord) -> dict:
    return {"id": r.id, "title": r.title, "status": r.status, "pages": r.page_count,
            "size_bytes": r.size_bytes, "uploaded_at": r.uploaded_at, "extracted": r.extracted}


def has_relationship(db: Session, doctor_id: int, patient_id: int) -> bool:
    return db.scalar(select(Appointment.id).where(
        Appointment.doctor_id == doctor_id, Appointment.patient_id == patient_id,
        Appointment.status != "cancelled").limit(1)) is not None


def has_consent(db: Session, doctor_id: int, patient_id: int, purpose: str) -> bool:
    return db.scalar(select(Consent.id).where(
        Consent.doctor_id == doctor_id, Consent.patient_id == patient_id, Consent.purpose == purpose,
        Consent.revoked_at.is_(None)).limit(1)) is not None


def require_relationship(db: Session, doctor_id: int, patient_id: int) -> None:
    if not has_relationship(db, doctor_id, patient_id):
        raise HTTPException(404, "Patient not found")  # 404 so ids cannot be probed

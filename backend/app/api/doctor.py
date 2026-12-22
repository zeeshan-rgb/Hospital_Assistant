from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import schemas, security
from ..db import get_db
from ..models import (
    Appointment,
    Availability,
    Consultation,
    Department,
    Doctor,
    Handover,
    MedicalRecord,
    MedicationReminder,
    Patient,
    Prescription,
)
from ..services.appointments import notify
from .common import appointment_out, consultation_out, doctor_out, has_consent, record_out, require_relationship

router = APIRouter(prefix="/doctor", tags=["doctor"])


@router.get("/profile")
def profile(doctor: Doctor = Depends(security.current_doctor)):
    return doctor_out(doctor)


@router.put("/profile")
def update_profile(body: schemas.DoctorProfile, doctor: Doctor = Depends(security.current_doctor),
                   db: Session = Depends(get_db)):
    if body.department_id and not db.get(Department, body.department_id):
        raise HTTPException(422, "Unknown department")
    doctor.specialization, doctor.bio, doctor.department_id = body.specialization, body.bio, body.department_id
    db.commit()
    db.refresh(doctor)
    return doctor_out(doctor)


@router.get("/availability")
def availability(doctor: Doctor = Depends(security.current_doctor), db: Session = Depends(get_db)):
    rows = db.scalars(select(Availability).where(Availability.doctor_id == doctor.id)
                      .order_by(Availability.weekday, Availability.start_time))
    return [{"weekday": w.weekday, "start_time": w.start_time, "end_time": w.end_time,
             "slot_minutes": w.slot_minutes} for w in rows]


@router.put("/availability")
def set_availability(windows: list[schemas.Window], doctor: Doctor = Depends(security.current_doctor),
                     db: Session = Depends(get_db)):
    """Replaces the weekly schedule. Existing appointments are kept."""
    ordered = sorted(windows, key=lambda w: (w.weekday, w.start_time))
    if any(a.weekday == b.weekday and b.start_time < a.end_time for a, b in zip(ordered, ordered[1:], strict=False)):
        raise HTTPException(422, "Schedule windows on the same day must not overlap")
    db.execute(delete(Availability).where(Availability.doctor_id == doctor.id))
    db.add_all(Availability(doctor_id=doctor.id, **w.model_dump()) for w in ordered)
    db.commit()
    return availability(doctor, db)


@router.get("/patients")
def patients(doctor: Doctor = Depends(security.current_doctor), db: Session = Depends(get_db)):
    ids = select(Appointment.patient_id).where(Appointment.doctor_id == doctor.id, Appointment.status != "cancelled")
    rows = db.scalars(select(Patient).where(Patient.id.in_(ids)))
    return [{"id": p.id, "name": p.user.full_name} for p in rows]


@router.get("/patients/{patient_id}")
def patient_history(patient_id: int, request: Request, doctor: Doctor = Depends(security.current_doctor),
                    db: Session = Depends(get_db)):
    require_relationship(db, doctor.id, patient_id)
    patient = db.get(Patient, patient_id)
    share_records = has_consent(db, doctor.id, patient_id, "records")
    share_handover = has_consent(db, doctor.id, patient_id, "handover")
    mine = (Appointment.doctor_id == doctor.id, Appointment.patient_id == patient_id)
    out = {
        "id": patient.id, "name": patient.user.full_name, "date_of_birth": patient.date_of_birth,
        "gender": patient.gender,
        "appointments": [appointment_out(a) for a in db.scalars(
            select(Appointment).where(*mine).order_by(Appointment.starts_at.desc())).unique()],
        "consultations": [consultation_out(c, True) for c in db.scalars(
            select(Consultation).join(Appointment).where(*mine).order_by(Consultation.id.desc())).unique()],
        "records_shared": share_records,
        "records": [record_out(r) for r in db.scalars(select(MedicalRecord).where(
            MedicalRecord.patient_id == patient_id))] if share_records else [],
        "handovers": [{"id": h.id, "summary": h.summary, "created_at": h.created_at} for h in db.scalars(
            select(Handover).where(Handover.patient_id == patient_id, Handover.doctor_id == doctor.id)
            .order_by(Handover.id.desc()))] if share_handover else [],
    }
    security.audit(db, doctor.user, "patient.viewed", "patient", patient_id, request)
    db.commit()
    return out


@router.post("/appointments/{appointment_id}/consultation", status_code=201)
def consult(appointment_id: int, body: schemas.ConsultationIn, request: Request,
            doctor: Doctor = Depends(security.current_doctor), db: Session = Depends(get_db)):
    appt = db.get(Appointment, appointment_id)
    if not appt or appt.doctor_id != doctor.id:
        raise HTTPException(404, "Appointment not found")
    if appt.status != "booked":
        raise HTTPException(409, "This appointment is already closed")
    # Fifteen minutes of grace allows a consultation that starts early.
    if appt.starts_at > datetime.now(timezone.utc) + timedelta(minutes=15):
        raise HTTPException(409, "A consultation cannot be recorded before the appointment time")
    consultation = Consultation(appointment_id=appt.id, notes=body.notes, patient_summary=body.patient_summary)
    db.add(consultation)
    try:
        db.flush()
    except IntegrityError:  # another request saved this appointment's consultation first
        db.rollback()
        raise HTTPException(409, "This appointment is already closed")
    for item in body.prescriptions:
        prescription = Prescription(consultation_id=consultation.id, **item.model_dump(exclude={"times"}))
        db.add(prescription)
        db.flush()
        db.add_all(MedicationReminder(prescription_id=prescription.id, patient_id=appt.patient_id, time_of_day=t)
                   for t in sorted(set(item.times)))
    appt.status = "completed"
    notify(db, appt.patient.user_id, f"Your consultation summary from {doctor.user.full_name} is ready")
    security.audit(db, doctor.user, "consultation.recorded", "consultation", consultation.id, request)
    db.commit()
    return {"id": consultation.id}

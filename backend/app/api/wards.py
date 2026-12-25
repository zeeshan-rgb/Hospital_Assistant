"""Beds. A doctor admits and discharges; a nurse sees the wards and moves patients between beds."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import schemas, security
from ..db import get_db
from ..models import Admission, Bed, Discharge, Doctor, User, Ward
from ..permissions import enabled
from ..services.appointments import notify
from .doctor import own_visit

router = APIRouter(tags=["wards"])


def require_wards() -> None:
    if not enabled("nurse"):
        raise HTTPException(404, "This module is switched off")


def beds(db: Session) -> list[tuple[Bed, Admission | None]]:
    occupied = {a.bed_id: a for a in db.scalars(select(Admission).where(Admission.discharged_at.is_(None))).unique()}
    rows = db.scalars(select(Bed).join(Bed.ward).order_by(Ward.name, Bed.label)).unique()
    return [(b, occupied.get(b.id)) for b in rows]


def place(db: Session) -> None:
    """The unique indexes decide a race for a bed."""
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        name = getattr(getattr(exc.orig, "diag", None), "constraint_name", "")
        if name == "uq_bed_occupied":
            raise HTTPException(409, "That bed has just been taken")
        if name == "uq_patient_admitted":
            raise HTTPException(409, "This patient is already admitted")
        raise HTTPException(409, "This visit already has an admission")


@router.get("/doctor/beds", dependencies=[Depends(security.current_doctor)])
def free_beds(db: Session = Depends(get_db)):
    if not enabled("nurse"):
        return []
    return [{"id": b.id, "label": b.label, "ward": b.ward.name} for b, taken in beds(db) if not taken]


@router.post("/doctor/appointments/{appointment_id}/admission", status_code=201,
             dependencies=[Depends(require_wards)])
def admit(appointment_id: int, body: schemas.AdmitIn, request: Request,
          doctor: Doctor = Depends(security.current_doctor), db: Session = Depends(get_db)):
    appt = own_visit(db, doctor, appointment_id)
    bed = db.get(Bed, body.bed_id)
    if not bed:
        raise HTTPException(404, "Bed not found")
    db.add(Admission(appointment_id=appt.id, patient_id=appt.patient_id, bed_id=bed.id))
    notify(db, appt.patient.user_id, f"You have been admitted to {bed.ward.name}, bed {bed.label}")
    security.audit(db, doctor.user, "admission.created", "appointment", appt.id, request)
    place(db)
    return {"ok": True}


@router.post("/doctor/admissions/{admission_id}/discharge", dependencies=[Depends(require_wards)])
def release(admission_id: int, request: Request, doctor: Doctor = Depends(security.current_doctor),
            db: Session = Depends(get_db)):
    row = db.get(Admission, admission_id)
    if not row or row.appointment.doctor_id != doctor.id:
        raise HTTPException(404, "Admission not found")
    if not db.scalar(select(Discharge.id).where(Discharge.appointment_id == row.appointment_id)):
        raise HTTPException(409, "Sign the discharge summary first")
    changed = db.execute(update(Admission).where(Admission.id == row.id, Admission.discharged_at.is_(None))
                         .values(discharged_at=datetime.now(timezone.utc)))
    if not changed.rowcount:
        raise HTTPException(409, "This patient has already been discharged")
    security.audit(db, doctor.user, "admission.discharged", "admission", row.id, request)
    db.commit()
    return {"ok": True}


@router.get("/nursing/wards")
def wards(request: Request, user: User = Depends(security.require("ward.view")), db: Session = Depends(get_db)):
    out = [{"bed_id": b.id, "ward": b.ward.name, "bed": b.label,
            "admission_id": a.id if a else None,
            "patient": a.appointment.patient.user.full_name if a else None,
            "doctor": a.appointment.doctor.user.full_name if a else None,
            "since": a.admitted_at if a else None} for b, a in beds(db)]
    security.audit(db, user, "wards.viewed", request=request)
    db.commit()
    return out


@router.post("/nursing/admissions/{admission_id}/transfer")
def transfer(admission_id: int, body: schemas.AdmitIn, request: Request,
             user: User = Depends(security.require("ward.view")), db: Session = Depends(get_db)):
    row = db.get(Admission, admission_id)
    if not row or row.discharged_at:
        raise HTTPException(404, "Admission not found")
    if not db.get(Bed, body.bed_id):
        raise HTTPException(404, "Bed not found")
    row.bed_id = body.bed_id
    security.audit(db, user, "admission.transferred", "admission", row.id, request)
    place(db)
    return {"ok": True}

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import false, select
from sqlalchemy.orm import Session

from .. import schemas, security
from ..db import get_db
from ..models import Appointment, Doctor, Patient, User, Visit
from ..services import appointments as svc
from .common import appointment_out
from .paging import Page

router = APIRouter(prefix="/appointments", tags=["appointments"])


def scoped(db: Session, user: User):
    query = select(Appointment)
    if user.role == "admin":
        return query
    if user.role == "patient":
        return query.where(Appointment.patient_id.in_(select(Patient.id).where(Patient.user_id == user.id)))
    elif user.role == "doctor":
        return query.where(Appointment.doctor_id.in_(select(Doctor.id).where(Doctor.user_id == user.id)))
    else:
        return query.where(false())  # any other role sees none, even if a permission is granted by mistake


def owned(db: Session, user: User, appointment_id: int) -> Appointment:
    appt = db.scalars(scoped(db, user).where(Appointment.id == appointment_id)).unique().one_or_none()
    if not appt:
        raise HTTPException(404, "Appointment not found")
    return appt


def require_open(appt: Appointment) -> None:
    if appt.status != "booked" or appt.starts_at <= datetime.now(timezone.utc):
        raise HTTPException(409, "Only upcoming booked appointments can be changed")


def require_not_arrived(db: Session, appt: Appointment) -> None:
    if db.scalar(select(Visit.id).where(Visit.appointment_id == appt.id)):
        raise HTTPException(409, "This visit is already checked in. Please speak to the front desk.")


def tell_both(db: Session, appt: Appointment, verb: str) -> None:
    when = svc.describe(appt.starts_at)
    svc.notify(db, appt.patient.user_id, f"Appointment with {appt.doctor.user.full_name} {verb}: {when}")
    svc.notify(db, appt.doctor.user_id, f"Appointment with {appt.patient.user.full_name} {verb}: {when}")


@router.get("")
def list_appointments(response: Response, limit: int | None = None, offset: int = 0,
                      user: User = Depends(security.require("appointment.own")), db: Session = Depends(get_db)):
    query = scoped(db, user).order_by(Appointment.starts_at.desc(), Appointment.id.desc())
    rows = db.scalars(Page(200).apply(db, response, query, limit, offset)).unique()
    return [appointment_out(a) for a in rows]


@router.post("", status_code=201)
def book(body: schemas.Book, request: Request, patient: Patient = Depends(security.current_patient),
         db: Session = Depends(get_db)):
    start, end = svc.find_slot(db, body.doctor_id, body.starts_at)
    appt = Appointment(patient_id=patient.id, doctor_id=body.doctor_id, starts_at=start, ends_at=end,
                       reason=body.reason)
    db.add(appt)
    svc.commit_booking(db)
    db.refresh(appt)
    tell_both(db, appt, "booked")
    security.audit(db, patient.user, "appointment.booked", "appointment", appt.id, request)
    db.commit()
    return appointment_out(appt)


@router.post("/{appointment_id}/cancel")
def cancel(appointment_id: int, request: Request, user: User = Depends(security.require("appointment.own")),
           db: Session = Depends(get_db)):
    appt = owned(db, user, appointment_id)
    require_open(appt)
    require_not_arrived(db, appt)
    appt.status = "cancelled"
    tell_both(db, appt, "cancelled")
    security.audit(db, user, "appointment.cancelled", "appointment", appt.id, request)
    db.commit()
    return appointment_out(appt)


@router.post("/{appointment_id}/reschedule")
def reschedule(appointment_id: int, body: schemas.Reschedule, request: Request,
               user: User = Depends(security.require("appointment.reschedule")), db: Session = Depends(get_db)):
    appt = owned(db, user, appointment_id)
    require_open(appt)
    require_not_arrived(db, appt)
    appt.starts_at, appt.ends_at = svc.find_slot(db, appt.doctor_id, body.starts_at)
    tell_both(db, appt, "moved")
    security.audit(db, user, "appointment.rescheduled", "appointment", appt.id, request)
    svc.commit_booking(db)
    return appointment_out(appt)

"""What a doctor orders. Each order hangs off the doctor's own appointment, which is the care relationship."""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import schemas, security
from ..db import get_db
from ..models import Appointment, Consultation, Department, Discharge, Doctor, LabOrder, Referral
from ..permissions import enabled
from ..services import care
from ..services.appointments import notify
from .doctor import own_visit

router = APIRouter(prefix="/doctor", tags=["orders"])


def saved(db: Session, doctor: Doctor, appt: Appointment, action: str, row, message: str, request: Request) -> dict:
    db.add(row)
    db.flush()
    notify(db, appt.patient.user_id, message)
    security.audit(db, doctor.user, action, "appointment", appt.id, request)
    db.commit()
    return {"id": row.id}


@router.get("/tests", dependencies=[Depends(security.current_doctor)])
def catalogue():
    return [{"code": code, "name": name} for code, (name, _) in care.TESTS.items()] if enabled("lab_technician") else []


@router.post("/appointments/{appointment_id}/orders", status_code=201)
def order_test(appointment_id: int, body: schemas.LabOrderIn, request: Request,
               doctor: Doctor = Depends(security.current_doctor), db: Session = Depends(get_db)):
    appt = own_visit(db, doctor, appointment_id)
    if not enabled("lab_technician"):
        raise HTTPException(404, "This module is switched off")
    if body.test_code not in care.TESTS:
        raise HTTPException(422, "Unknown test")
    if db.scalar(select(LabOrder.id).where(LabOrder.appointment_id == appt.id, LabOrder.test_code == body.test_code,
                                           LabOrder.status != "cancelled")):
        raise HTTPException(409, "This test is already ordered for this visit")
    name = care.TESTS[body.test_code][0]
    return saved(db, doctor, appt, "lab.ordered", LabOrder(appointment_id=appt.id, **body.model_dump()),
                 f"{doctor.user.full_name} ordered a test for you: {name}", request)


@router.post("/orders/{order_id}/cancel")
def cancel_order(order_id: int, request: Request, doctor: Doctor = Depends(security.current_doctor),
                 db: Session = Depends(get_db)):
    order = db.get(LabOrder, order_id)
    if not order or order.appointment.doctor_id != doctor.id:
        raise HTTPException(404, "Order not found")
    changed = db.execute(update(LabOrder).where(LabOrder.id == order_id, LabOrder.status == "ordered")
                         .values(status="cancelled"))
    if not changed.rowcount:
        raise HTTPException(409, "The laboratory has already started on this order")
    security.audit(db, doctor.user, "lab.cancelled", "lab_order", order_id, request)
    db.commit()
    return {"ok": True}


@router.post("/appointments/{appointment_id}/referrals", status_code=201)
def refer(appointment_id: int, body: schemas.ReferralIn, request: Request,
          doctor: Doctor = Depends(security.current_doctor), db: Session = Depends(get_db)):
    appt = own_visit(db, doctor, appointment_id)
    department = db.get(Department, body.department_id)
    if not department:
        raise HTTPException(422, "Unknown department")
    return saved(db, doctor, appt, "referral.created", Referral(appointment_id=appt.id, **body.model_dump()),
                 f"{doctor.user.full_name} referred you to {department.name}", request)


@router.post("/appointments/{appointment_id}/discharge", status_code=201)
def discharge(appointment_id: int, body: schemas.DischargeIn, request: Request,
              doctor: Doctor = Depends(security.current_doctor), db: Session = Depends(get_db)):
    appt = own_visit(db, doctor, appointment_id)
    if not db.scalar(select(Consultation.id).where(Consultation.appointment_id == appt.id)):
        raise HTTPException(409, "Record the consultation before the discharge summary")
    try:
        return saved(db, doctor, appt, "discharge.signed", Discharge(appointment_id=appt.id, **body.model_dump()),
                     f"Your discharge summary from {doctor.user.full_name} is ready", request)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A discharge summary has already been signed for this visit")

"""Video for a booked appointment. The server only passes connection details between the two browsers;
sound and picture go directly from one to the other and are not recorded."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .. import schemas, security
from ..db import get_db
from ..models import Appointment, CallSignal, Doctor, Patient, User
from ..services.appointments import notify

router = APIRouter(prefix="/appointments/{appointment_id}/call", tags=["telehealth"])


def party(db: Session, user: User, appointment_id: int) -> tuple[Appointment, str]:
    appt = db.get(Appointment, appointment_id)
    if appt and user.role == "patient":
        if db.scalar(select(Patient.id).where(Patient.user_id == user.id)) == appt.patient_id:
            return appt, "patient"
    elif appt and user.role == "doctor":
        doctor = db.scalar(select(Doctor).where(Doctor.user_id == user.id, Doctor.is_approved))
        if doctor and doctor.id == appt.doctor_id:
            return appt, "doctor"
    raise HTTPException(404, "Appointment not found")


caller = security.require("call.join")


@router.get("")
def signals(appointment_id: int, after: int = 0, user: User = Depends(caller), db: Session = Depends(get_db)):
    appt, side = party(db, user, appointment_id)
    rows = db.scalars(select(CallSignal).where(CallSignal.appointment_id == appt.id, CallSignal.id > after,
                                               CallSignal.sender != side).order_by(CallSignal.id))
    return {"side": side, "with": appt.doctor.user.full_name if side == "patient" else appt.patient.user.full_name,
            "open": appt.status == "booked",
            "signals": [{"id": s.id, "kind": s.kind, "payload": s.payload} for s in rows]}


@router.post("", status_code=201, dependencies=[Depends(security.rate_limit("call", 60, 60, per_user=True))])
def send(appointment_id: int, body: schemas.SignalIn, request: Request, user: User = Depends(caller),
         db: Session = Depends(get_db)):
    appt, side = party(db, user, appointment_id)
    if appt.status != "booked":
        raise HTTPException(409, "This appointment is closed")
    if body.kind == "join":
        # a fresh join clears the last attempt, so it cannot be replayed; the other person's "join" stays
        db.execute(delete(CallSignal).where(CallSignal.appointment_id == appt.id,
                                            (CallSignal.sender == side) | (CallSignal.kind != "join")))
        security.audit(db, user, "call.joined", "appointment", appt.id, request)
        if side == "doctor":
            notify(db, appt.patient.user_id, f"{appt.doctor.user.full_name} has joined your video visit")
    if body.kind == "bye":
        db.execute(delete(CallSignal).where(CallSignal.appointment_id == appt.id, CallSignal.sender == side))
    if (body.kind == "offer" and side != "doctor") or (body.kind == "answer" and side != "patient"):
        raise HTTPException(409, "The doctor's browser starts the connection")
    row = CallSignal(appointment_id=appt.id, sender=side, kind=body.kind, payload=body.payload,
                     at=datetime.now(timezone.utc))
    db.add(row)
    db.commit()
    return {"id": row.id}

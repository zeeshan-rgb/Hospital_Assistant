import re
import secrets
from datetime import datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import schemas, security
from ..db import get_db
from ..models import Appointment, Doctor, Patient, User, Visit
from ..services import visits
from ..services.appointments import tz

router = APIRouter(prefix="/reception", tags=["reception"])
desk = security.require("reception.manage")


def number(patient_id: int) -> str:
    return f"MN-{patient_id:06d}"


def person(p: Patient) -> dict:
    """Just enough to tell two people apart at the desk."""
    return {"id": p.id, "number": number(p.id), "name": p.user.full_name, "date_of_birth": p.date_of_birth,
            "phone": p.phone}


def phone_key(column):
    return func.right(func.regexp_replace(column, r"\D", "", "g"), 10)


@router.get("/today")
def today(request: Request, user: User = Depends(security.require("reception.view")), db: Session = Depends(get_db)):
    """Who is expected today. The reason for a visit is clinical and is not sent to the front desk."""
    start = datetime.combine(datetime.now(tz()).date(), time.min, tz())
    rows = db.scalars(select(Appointment).where(
        Appointment.starts_at >= start, Appointment.starts_at < start + timedelta(days=1))
        .order_by(Appointment.starts_at, Appointment.id)).unique()
    arrived = {v.appointment_id: v for v in visits.today(db)}
    out = [{"id": a.id, "starts_at": a.starts_at, "status": a.status, "patient": a.patient.user.full_name,
            "number": number(a.patient_id), "doctor": a.doctor.user.full_name,
            "department": a.doctor.department.name if a.doctor.department else None,
            "visit_id": v.id if (v := arrived.get(a.id)) else None,
            "token": visits.label(v) if v else None, "stage": v.stage if v else None} for a in rows]
    security.audit(db, user, "reception.viewed", request=request)
    db.commit()
    return out


@router.get("/patients")
def find_patients(request: Request, q: str = Query(min_length=2, max_length=80), user: User = Depends(desk),
                  db: Session = Depends(get_db)):
    term = q.strip()
    matches = [User.full_name.icontains(term, autoescape=True), Patient.phone.icontains(term, autoescape=True)]
    if found := re.fullmatch(r"(?i)mn-?(\d{1,9})", term):
        matches.append(Patient.id == int(found[1]))
    rows = db.scalars(select(Patient).join(Patient.user).where(User.is_active, or_(*matches))
                      .order_by(User.full_name).limit(10)).unique()
    out = [person(p) for p in rows]
    security.audit(db, user, "reception.searched", request=request)
    db.commit()
    return out


@router.post("/patients", status_code=201)
def register_patient(body: schemas.RegisterPatient, request: Request, response: Response,
                     user: User = Depends(desk), db: Session = Depends(get_db)):
    digits = re.sub(r"\D", "", body.phone)[-10:]
    same = [phone_key(Patient.phone) == digits]
    if body.date_of_birth:
        same.append((func.lower(User.full_name) == body.full_name.strip().lower())
                    & (Patient.date_of_birth == body.date_of_birth))
    if not body.confirm_new:
        found = db.scalars(select(Patient).join(Patient.user).where(or_(*same)).limit(5)).unique().all()
        if found:
            response.status_code = 200
            return {"created": False, "matches": [person(p) for p in found]}
    # no usable password: the administrator sends a reset link if the person wants to sign in
    account = User(email=(body.email or f"desk-{secrets.token_hex(8)}@no-email.invalid").lower(),
                   full_name=body.full_name.strip(), role="patient",
                   password_hash=security.hash_password(secrets.token_urlsafe(32)))
    db.add(account)
    try:
        db.flush()
    except IntegrityError:
        raise HTTPException(409, "An account with this email already exists")
    patient = Patient(user_id=account.id, phone=body.phone, date_of_birth=body.date_of_birth, gender=body.gender)
    db.add(patient)
    db.flush()
    security.audit(db, user, "patient.registered", "patient", patient.id, request)
    db.commit()
    db.refresh(patient)
    return {"created": True, "patient": person(patient)}


def arrived(db: Session, visit: Visit, user: User, request: Request) -> dict:
    security.audit(db, user, "visit.checked_in", "visit", visit.id, request)
    db.commit()
    return {"visit_id": visit.id, "token": visits.label(visit), "stage": visit.stage,
            "patient": visit.appointment.patient.user.full_name,
            "doctor": visit.appointment.doctor.user.full_name, "department": visit.department.name}


@router.post("/check-ins", status_code=201,
             dependencies=[Depends(security.rate_limit("check-in", 120, 300, per_user=True))])
def check_in(body: schemas.CheckIn, request: Request, user: User = Depends(desk), db: Session = Depends(get_db)):
    appointment = visits.by_code(db, body.code) if body.code else db.get(Appointment, body.appointment_id)
    if not appointment:
        raise HTTPException(404, "Appointment not found")
    return arrived(db, visits.check_in(db, appointment, user), user, request)


@router.post("/walk-ins", status_code=201)
def walk_in(body: schemas.WalkIn, request: Request, user: User = Depends(desk), db: Session = Depends(get_db)):
    doctor = db.get(Doctor, body.doctor_id)
    if not doctor or not doctor.is_approved or not doctor.user.is_active:
        raise HTTPException(404, "Doctor not found")
    if not db.get(Patient, body.patient_id):
        raise HTTPException(404, "Patient not found")
    appointment = visits.walk_in(db, body.patient_id, doctor)
    return arrived(db, visits.check_in(db, appointment, user), user, request)


@router.post("/visits/{visit_id}/leave")
def leave(visit_id: int, request: Request, user: User = Depends(desk), db: Session = Depends(get_db)):
    """The patient has gone without being seen."""
    visit = db.get(Visit, visit_id)
    if not visit or visit.day != visits.today_date():
        raise HTTPException(404, "Visit not found")
    visits.move(db, visit, "left", user)
    visit.appointment.status = "cancelled"
    security.audit(db, user, "visit.left", "visit", visit.id, request)
    db.commit()
    return {"ok": True}

"""A nurse sees a patient only while that patient has an open visit today, and each look is recorded."""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import schemas, security
from ..db import get_db
from ..models import Observation, User, Visit
from ..services import visits

router = APIRouter(prefix="/nursing", tags=["nursing"])
nurse = security.require("nursing.intake")


def summary(v: Visit) -> dict:
    a = v.appointment
    born, today = a.patient.date_of_birth, visits.today_date()
    age = today.year - born.year - ((today.month, today.day) < (born.month, born.day)) if born else None
    return {"visit_id": v.id, "token": visits.label(v), "stage": v.stage, "patient": a.patient.user.full_name,
            "age": age, "gender": a.patient.gender, "doctor": a.doctor.user.full_name, "reason": a.reason}


def open_visit(db: Session, visit_id: int) -> Visit:
    visit = db.get(Visit, visit_id)
    if not visit or visit.day != visits.today_date() or visit.stage not in visits.OPEN:
        raise HTTPException(404, "Visit not found")
    return visit


@router.get("/queue")
def queue(request: Request, user: User = Depends(nurse), db: Session = Depends(get_db)):
    out = [summary(v) for v in visits.today(db) if v.stage in ("checked_in", "intake")]
    security.audit(db, user, "nursing.queue_viewed", request=request)
    db.commit()
    return out


@router.get("/visits/{visit_id}")
def detail(visit_id: int, request: Request, user: User = Depends(nurse), db: Session = Depends(get_db)):
    visit = open_visit(db, visit_id)
    security.audit(db, user, "patient.viewed", "patient", visit.appointment.patient_id, request)
    db.commit()
    return {**summary(visit), "observations": visits.observations(db, visit.id)}


@router.post("/visits/{visit_id}/start")
def start(visit_id: int, request: Request, user: User = Depends(nurse), db: Session = Depends(get_db)):
    visit = open_visit(db, visit_id)
    visits.move(db, visit, "intake", user)
    security.audit(db, user, "visit.intake_started", "visit", visit.id, request)
    db.commit()
    return {"ok": True}


@router.post("/visits/{visit_id}/observations", status_code=201)
def observe(visit_id: int, body: schemas.ObservationIn, request: Request, user: User = Depends(nurse),
            db: Session = Depends(get_db)):
    visit = open_visit(db, visit_id)
    if visit.stage == "checked_in":
        raise HTTPException(409, "Start the intake first")
    if body.replaces_id:
        old = db.get(Observation, body.replaces_id)
        if not old or old.visit_id != visit.id:
            raise HTTPException(404, "Entry not found")
    db.add(Observation(visit_id=visit.id, author_id=user.id, **body.model_dump()))
    try:
        db.flush()
    except IntegrityError:
        raise HTTPException(409, "That entry has already been corrected. Please refresh.")
    security.audit(db, user, "observation.recorded", "visit", visit.id, request)
    db.commit()
    return visits.observations(db, visit.id)


@router.post("/visits/{visit_id}/ready")
def ready(visit_id: int, request: Request, user: User = Depends(nurse), db: Session = Depends(get_db)):
    visit = open_visit(db, visit_id)
    visits.move(db, visit, "waiting", user)
    security.audit(db, user, "visit.ready", "visit", visit.id, request)
    db.commit()
    return {"ok": True}

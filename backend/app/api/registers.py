from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import schemas, security
from ..db import get_db
from ..models import Appointment, Case, CaseEvent, Doctor, Patient, User
from ..services import registers
from ..services.appointments import notify, tz
from .common import require_relationship

router = APIRouter(tags=["registers"])
use = security.require("registers.use")
KINDS = registers.KINDS


def today():
    return datetime.now(tz()).date()


def approved(db: Session, user: User) -> Doctor | None:
    if user.role != "doctor":
        return None
    return security.current_doctor(user, db)  # refuses an unapproved doctor


def kind_for(name: str, user: User) -> registers.Kind:
    kind = KINDS.get(name)
    if not kind:
        raise HTTPException(404, "No such register")
    movers = set().union(*kind.moves.values()) if kind.moves else set()
    if user.role not in kind.create | kind.view | movers:
        raise HTTPException(403, "You do not have permission to do this")
    return kind


def visible(case: Case, kind: registers.Kind, user: User) -> bool:
    movers = set().union(*kind.moves.values()) if kind.moves else set()
    return case.created_by == user.id or user.role in kind.view or (user.role in movers - kind.create)


def moves(case: Case, kind: registers.Kind, user: User) -> list[str]:
    return [to for (start, to), roles in kind.moves.items()
            if start == case.status and user.role in roles
            and (to not in kind.own_only or case.created_by == user.id)
            and (user.role != "doctor" or case.created_by == user.id)]


def out(db: Session, case: Case, kind: registers.Kind, user: User | None) -> dict:
    events = db.execute(select(CaseEvent, User.full_name).outerjoin(User, User.id == CaseEvent.actor_id)
                        .where(CaseEvent.case_id == case.id).order_by(CaseEvent.id))
    return {"id": case.id, "status": case.status, "created_at": case.created_at,
            "patient": db.get(Patient, case.patient_id).user.full_name if case.patient_id else None,
            "fields": [{"label": f.label, "value": case.data[f.name]} for f in kind.fields]
            + ([{"label": "Units issued", "value": case.data["issued_units"]}] if "issued_units" in case.data else []),
            "moves": moves(case, kind, user) if user else [],
            "history": [{"status": e.status, "note": e.note, "at": e.at, "by": name if user else None}
                        for e, name in events]}


@router.get("/registers")
def catalogue(user: User = Depends(use)):
    result = []
    for name, kind in KINDS.items():
        movers = set().union(*kind.moves.values()) if kind.moves else set()
        if user.role in kind.create | kind.view | movers:
            result.append({"kind": name, "label": kind.label, "group": kind.group, "patient": kind.patient,
                           "can_create": user.role in kind.create,
                           "fields": [{"name": f.name, "label": f.label, "type": f.type, "options": f.options}
                                      for f in kind.fields]})
    return result


@router.get("/registers/patients")
def my_patients(user: User = Depends(use), db: Session = Depends(get_db)):
    """For the patient picker. Only a doctor opens patient rows, and only for their own patients."""
    doctor = approved(db, user)
    if not doctor:
        return []
    ids = select(Appointment.patient_id).where(Appointment.doctor_id == doctor.id, Appointment.status != "cancelled")
    return [{"id": p.id, "name": p.user.full_name}
            for p in db.scalars(select(Patient).where(Patient.id.in_(ids))).unique()]


@router.get("/registers/mine")
def mine(patient: Patient = Depends(security.current_patient), db: Session = Depends(get_db)):
    found = db.scalars(select(Case).where(Case.patient_id == patient.id).order_by(Case.id.desc()))
    return [{**out(db, c, KINDS[c.kind], None), "label": KINDS[c.kind].label}
            for c in found if c.status in KINDS[c.kind].shows_patient]


@router.get("/registers/{name}")
def entries(name: str, request: Request, user: User = Depends(use), db: Session = Depends(get_db)):
    kind = kind_for(name, user)
    approved(db, user)
    found = db.scalars(select(Case).where(Case.kind == name).order_by(Case.id.desc()).limit(500))
    result = [out(db, c, kind, user) for c in found if visible(c, kind, user)]
    if kind.patient:
        security.audit(db, user, f"register.viewed.{name}", request=request)
        db.commit()
    return result


@router.post("/registers/{name}", status_code=201)
def open_entry(name: str, body: schemas.CaseIn, request: Request, user: User = Depends(use),
               db: Session = Depends(get_db)):
    kind = kind_for(name, user)
    if user.role not in kind.create:
        raise HTTPException(403, "You do not have permission to do this")
    doctor = approved(db, user)
    if kind.patient:
        if not body.patient_id or not doctor:
            raise HTTPException(422, "Choose the patient")
        require_relationship(db, doctor.id, body.patient_id)
    data = registers.clean(kind, body.data)
    registers.lock(db, name)
    registers.check_new(db, name, data, today())
    case = Case(kind=name, status=kind.start, data=data, created_by=user.id,
                patient_id=body.patient_id if kind.patient else None)
    db.add(case)
    db.flush()
    db.add(CaseEvent(case_id=case.id, actor_id=user.id, status=kind.start))
    security.audit(db, user, f"register.opened.{name}", "case", case.id, request)
    db.commit()
    return {"id": case.id}


@router.post("/registers/items/{item_id}/move")
def move(item_id: int, body: schemas.MoveIn, request: Request, user: User = Depends(use),
         db: Session = Depends(get_db)):
    case = db.get(Case, item_id)
    kind = case and KINDS[case.kind]
    movers = set().union(*kind.moves.values()) if kind and kind.moves else set()
    if not case or user.role not in kind.create | kind.view | movers or not visible(case, kind, user):
        raise HTTPException(404, "Entry not found")
    approved(db, user)
    registers.lock(db, "blood_unit" if case.kind == "blood_request" else case.kind)
    db.refresh(case)
    if body.status not in moves(case, kind, user):
        raise HTTPException(409, "That step is not available for this entry")
    registers.check_move(db, case, body.status, body.note, today())
    case.status = body.status
    db.add(CaseEvent(case_id=case.id, actor_id=user.id, status=body.status, note=body.note.strip()))
    if case.patient_id and body.status in kind.shows_patient:
        notify(db, db.get(Patient, case.patient_id).user_id,
               f"{kind.label}: now {body.status.replace('_', ' ')}. See Tests and care.")
    security.audit(db, user, f"register.moved.{case.kind}", "case", case.id, request)
    db.commit()
    return {"ok": True}

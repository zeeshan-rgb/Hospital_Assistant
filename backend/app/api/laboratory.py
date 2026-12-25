"""From an ordered test to a verified result. The laboratory sees who the sample is from, not the clinical notes."""
import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from .. import schemas, security
from ..db import get_db
from ..models import LabOrder, User
from ..services import care, visits
from ..services.appointments import notify
from .reception import number

router = APIRouter(prefix="/lab", tags=["laboratory"])
technician = security.require("lab.work")


def work_item(o: LabOrder, people: dict[int, str]) -> dict:
    patient = o.appointment.patient
    born, today = patient.date_of_birth, visits.today_date()
    age = today.year - born.year - ((today.month, today.day) < (born.month, born.day)) if born else None
    measures = care.TESTS[o.test_code][1]
    have = {r["name"]: r["value"] for r in o.results}
    return {"id": o.id, "test": care.TESTS[o.test_code][0], "status": o.status, "note": o.note,
            "sample_code": o.sample_code, "ordered_at": o.ordered_at, "doctor": o.appointment.doctor.user.full_name,
            "patient": patient.user.full_name, "number": number(patient.id), "age": age, "gender": patient.gender,
            "measures": [{"name": n, "unit": u, "range": r, "value": have.get(n, "")} for n, u, r in measures],
            "comment": o.comment, "entered_by": people.get(o.entered_by), "verified_by": people.get(o.verified_by)}


@router.get("/orders")
def work(request: Request, user: User = Depends(technician), db: Session = Depends(get_db)):
    """Everything still open, oldest first, then the last twenty verified."""
    def run(query):
        return list(db.scalars(query).unique())

    rows = run(select(LabOrder).where(LabOrder.status.in_(["ordered", "collected", "entered"])).order_by(LabOrder.id))
    rows += run(select(LabOrder).where(LabOrder.status == "verified").order_by(LabOrder.verified_at.desc()).limit(20))
    ids = {i for o in rows for i in (o.entered_by, o.verified_by) if i}
    people = dict(db.execute(select(User.id, User.full_name).where(User.id.in_(ids))).all())
    security.audit(db, user, "lab.viewed", request=request)
    db.commit()
    return [work_item(o, people) for o in rows]


def step(db: Session, order_id: int, expected: str, user: User, action: str, request: Request, **values) -> LabOrder:
    """Changes the order only if it is still where the technician saw it."""
    order = db.get(LabOrder, order_id)
    if not order:
        raise HTTPException(404, "Order not found")
    changed = db.execute(update(LabOrder).where(LabOrder.id == order_id, LabOrder.status == expected).values(**values))
    if not changed.rowcount:
        raise HTTPException(409, "This order has moved on. Please refresh.")
    security.audit(db, user, action, "lab_order", order_id, request)
    db.refresh(order)
    return order


def now() -> datetime:
    return datetime.now(timezone.utc)


@router.post("/orders/{order_id}/collect")
def collect(order_id: int, request: Request, user: User = Depends(technician), db: Session = Depends(get_db)):
    order = step(db, order_id, "ordered", user, "lab.collected", request, status="collected",
                 sample_code=f"S-{order_id:05d}-{secrets.token_hex(2).upper()}", collected_by=user.id,
                 collected_at=now())
    db.commit()
    return {"sample_code": order.sample_code}


@router.post("/orders/{order_id}/results")
def enter(order_id: int, body: schemas.ResultIn, request: Request, user: User = Depends(technician),
          db: Session = Depends(get_db)):
    order = db.get(LabOrder, order_id)
    if not order:
        raise HTTPException(404, "Order not found")
    measures = care.TESTS[order.test_code][1]
    values = {k: v.strip() for k, v in body.values.items() if v.strip()}
    if not values or set(values) - {m[0] for m in measures} or any(len(v) > 40 for v in values.values()):
        raise HTTPException(422, "Give at least one value, using this test's measures")
    results = [{"name": n, "value": values[n], "unit": u, "range": r} for n, u, r in measures if n in values]
    step(db, order_id, "collected", user, "lab.entered", request, status="entered", results=results,
         comment=body.comment, entered_by=user.id, entered_at=now())
    db.commit()
    return {"ok": True}


@router.post("/orders/{order_id}/return")
def send_back(order_id: int, request: Request, user: User = Depends(technician), db: Session = Depends(get_db)):
    """Verification found a problem: the values go back for entry."""
    step(db, order_id, "entered", user, "lab.returned", request, status="collected", entered_by=None, entered_at=None)
    db.commit()
    return {"ok": True}


@router.post("/orders/{order_id}/verify")
def verify(order_id: int, request: Request, user: User = Depends(technician), db: Session = Depends(get_db)):
    order = step(db, order_id, "entered", user, "lab.verified", request, status="verified", verified_by=user.id,
                 verified_at=now())
    name, appt = care.TESTS[order.test_code][0], order.appointment
    notify(db, appt.patient.user_id, f"Your result is ready: {name}")
    notify(db, appt.doctor.user_id, f"Result verified for {appt.patient.user.full_name}: {name}")
    db.commit()
    return {"ok": True}

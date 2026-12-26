import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import schemas, security
from ..db import get_db
from ..models import Admission, Doctor, MonitorSession, User
from ..services import devices
from .wards import require_wards

router = APIRouter(tags=["devices"], dependencies=[Depends(require_wards)])


def out(admission: Admission, db: Session) -> list[dict]:
    rows = db.scalars(select(MonitorSession).where(MonitorSession.admission_id == admission.id)
                      .order_by(MonitorSession.id.desc()))
    result = []
    for s in rows:
        label, unit, *_ = devices.DEVICES[s.device]
        stopped = s.stopped_at or admission.discharged_at
        result.append({"id": s.id, "device": s.device, "label": label, "unit": unit, "started_at": s.started_at,
                       "stopped_at": stopped, "simulated": True,
                       "readings": devices.readings(s.device, s.seed, s.started_at, stopped)})
    return result


@router.get("/nursing/admissions/{admission_id}/monitors", dependencies=[Depends(security.require("ward.view"))])
def nurse_view(admission_id: int, db: Session = Depends(get_db)):
    admission = db.get(Admission, admission_id)
    if not admission:
        raise HTTPException(404, "Admission not found")
    return out(admission, db)


@router.get("/doctor/admissions/{admission_id}/monitors")
def doctor_view(admission_id: int, doctor: Doctor = Depends(security.current_doctor), db: Session = Depends(get_db)):
    admission = db.get(Admission, admission_id)
    if not admission or admission.appointment.doctor_id != doctor.id:
        raise HTTPException(404, "Admission not found")
    return out(admission, db)


@router.post("/nursing/admissions/{admission_id}/monitors", status_code=201)
def connect(admission_id: int, body: schemas.MonitorIn, request: Request,
            user: User = Depends(security.require("ward.view")), db: Session = Depends(get_db)):
    admission = db.get(Admission, admission_id)
    if not admission or admission.discharged_at:
        raise HTTPException(404, "Admission not found")
    row = MonitorSession(admission_id=admission.id, device=body.device, seed=secrets.randbelow(1_000_000))
    db.add(row)
    try:
        db.flush()
    except IntegrityError:
        raise HTTPException(409, "That monitor is already connected")
    security.audit(db, user, "monitor.connected", "admission", admission.id, request)
    db.commit()
    return {"id": row.id}


@router.post("/nursing/monitors/{monitor_id}/stop")
def disconnect(monitor_id: int, request: Request, user: User = Depends(security.require("ward.view")),
               db: Session = Depends(get_db)):
    row = db.get(MonitorSession, monitor_id)
    if not row or row.stopped_at:
        raise HTTPException(404, "Monitor not found")
    row.stopped_at = datetime.now(timezone.utc)
    security.audit(db, user, "monitor.stopped", "admission", row.admission_id, request)
    db.commit()
    return {"ok": True}

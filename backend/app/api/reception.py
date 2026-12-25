from datetime import datetime, time, timedelta

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import security
from ..db import get_db
from ..models import Appointment, User
from ..services.appointments import tz

router = APIRouter(prefix="/reception", tags=["reception"])


@router.get("/today")
def today(request: Request, user: User = Depends(security.require("reception.view")), db: Session = Depends(get_db)):
    """Who is expected today. The reason for a visit is clinical and is not sent to the front desk."""
    start = datetime.combine(datetime.now(tz()).date(), time.min, tz())
    rows = db.scalars(select(Appointment).where(
        Appointment.starts_at >= start, Appointment.starts_at < start + timedelta(days=1))
        .order_by(Appointment.starts_at, Appointment.id)).unique()
    out = [{"id": a.id, "starts_at": a.starts_at, "status": a.status, "patient": a.patient.user.full_name,
            "doctor": a.doctor.user.full_name,
            "department": a.doctor.department.name if a.doctor.department else None} for a in rows]
    security.audit(db, user, "reception.viewed", request=request)
    db.commit()
    return out

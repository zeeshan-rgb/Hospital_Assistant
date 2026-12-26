import base64
from datetime import datetime, time, timedelta

from fastapi import APIRouter, Depends
from reportlab.graphics import renderSVG
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import security
from ..db import get_db
from ..models import Appointment, Patient
from ..permissions import enabled
from ..services import visits
from ..services.appointments import tz

router = APIRouter(tags=["queue"])


def qr_picture(code: str) -> str:
    """The code as a QR image, for a scanner at the desk."""
    widget = QrCodeWidget(code)
    left, bottom, right, top = widget.getBounds()
    drawing = Drawing(160, 160, transform=[160 / (right - left), 0, 0, 160 / (top - bottom), 0, 0])
    drawing.add(widget)
    return "data:image/svg+xml;base64," + base64.b64encode(renderSVG.drawToString(drawing).encode()).decode()


@router.get("/queue/board", dependencies=[Depends(security.require("queue.board"))])
def board(db: Session = Depends(get_db)):
    """For a waiting-room screen: tokens only. No names, no doctors, no reasons."""
    departments: dict[str, dict] = {}
    for v in visits.today(db):
        if v.stage not in visits.OPEN:
            continue
        row = departments.setdefault(v.department.name, {"department": v.department.name, "now": [], "waiting": []})
        row["now" if v.stage == "consultation" else "waiting"].append(visits.label(v))
    return sorted(departments.values(), key=lambda d: d["department"])


@router.get("/visits/today")
def my_visits(patient: Patient = Depends(security.current_patient), db: Session = Depends(get_db)):
    """A patient's own arrivals: a check-in code before, a token after."""
    if not enabled("receptionist"):
        return []
    start = datetime.combine(visits.today_date(), time.min, tz())
    out = []
    for a in db.scalars(select(Appointment).where(
            Appointment.patient_id == patient.id, Appointment.status == "booked",
            Appointment.starts_at >= start, Appointment.starts_at < start + timedelta(days=1))
            .order_by(Appointment.starts_at)).unique():
        visit = visits.of_appointment(db, a.id)
        code = None if visit else visits.check_in_code(a)
        ahead = None
        if visit and visit.stage in ("checked_in", "intake", "waiting"):  # same doctor, earlier token
            ahead = sum(1 for v in visits.today(db) if v.stage in visits.OPEN and v.token < visit.token
                        and v.appointment.doctor_id == a.doctor_id)
        minutes = None if ahead is None else ahead * round((a.ends_at - a.starts_at).total_seconds() / 60)
        out.append({"appointment_id": a.id, "starts_at": a.starts_at, "doctor": a.doctor.user.full_name,
                    "code": code, "qr": qr_picture(code) if code else None,
                    "token": visits.label(visit) if visit else None, "stage": visit.stage if visit else None,
                    "ahead": ahead, "minutes": minutes})
    return out

from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import security
from ..db import get_db
from ..models import Department, Doctor, User
from ..services.appointments import day_slots
from .common import doctor_out

router = APIRouter(tags=["directory"], dependencies=[Depends(security.current_user)])


@router.get("/departments")
def departments(db: Session = Depends(get_db)):
    return [{"id": d.id, "name": d.name, "description": d.description}
            for d in db.scalars(select(Department).order_by(Department.name))]


@router.get("/doctors")
def doctors(department_id: int | None = None, db: Session = Depends(get_db)):
    query = select(Doctor).join(Doctor.user).where(Doctor.is_approved, User.is_active).order_by(User.full_name)
    if department_id:
        query = query.where(Doctor.department_id == department_id)
    return [doctor_out(d) for d in db.scalars(query).unique()]


@router.get("/doctors/{doctor_id}/slots")
def slots(doctor_id: int, day: date, db: Session = Depends(get_db)):
    doctor = db.get(Doctor, doctor_id)
    if not doctor or not doctor.is_approved or not doctor.user.is_active:
        return []
    return [{"starts_at": s, "ends_at": e} for s, e in day_slots(db, doctor_id, day)]

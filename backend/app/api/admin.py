import secrets
from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import permissions, schemas, security
from ..db import get_db
from ..models import AIMessage, Appointment, AuditLog, Department, Doctor, MedicalRecord, User, Visit
from ..services import analytics, governance, simulation
from ..services.appointments import notify, tz
from .paging import Page

admin_only = security.require("admin.manage")
router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(admin_only)])
# figures without patient names, shared with the operations manager
operations = APIRouter(prefix="/admin", tags=["operations"],
                       dependencies=[Depends(security.require("operations.view"))])


@operations.get("/stats")
def stats(db: Session = Depends(get_db)):
    def count(model, *where):
        return db.scalar(select(func.count()).select_from(model).where(*where))

    by_status = dict(db.execute(select(Appointment.status, func.count()).group_by(Appointment.status)).all())
    return {"patients": count(User, User.role == "patient"), "doctors": count(Doctor, Doctor.is_approved),
            "pending_doctors": count(Doctor, ~Doctor.is_approved), "records": count(MedicalRecord),
            "ai_questions": count(AIMessage, AIMessage.role == "user"),
            "appointments": {s: by_status.get(s, 0) for s in ("booked", "completed", "cancelled")}}


@operations.get("/analytics")
def intelligence(first: date | None = Query(None, alias="from"), last: date | None = Query(None, alias="to"),
                 department_id: int | None = None, db: Session = Depends(get_db)):
    today = datetime.now(tz()).date()
    first, last = first or today - timedelta(days=30), last or today + timedelta(days=14)
    if not 0 <= (last - first).days <= 366 or not 2000 <= first.year <= 2100:
        raise HTTPException(422, "Choose a start date on or before the end date, at most a year apart")
    return {**analytics.build(db, first, last, department_id),
            "assistant": analytics.assistant_use(db, first, last)}


@operations.post("/careflow/simulate",
             dependencies=[Depends(security.rate_limit("simulate", 30, 60, per_user=True))])
def careflow(body: schemas.SimulationIn):
    """Synthetic what-if model. Reads and writes no hospital records."""
    return {"runs": body.runs, "seed": body.seed,
            "results": [simulation.simulate(s.model_dump(), body.runs, body.seed) for s in body.scenarios]}


@router.get("/users")
def users(response: Response, q: str = "", limit: int | None = None, offset: int = 0,
          db: Session = Depends(get_db)):
    query = select(User).order_by(User.id.desc())
    if term := q.strip():
        query = query.where(or_(*(column.icontains(term, autoescape=True)
                                  for column in (User.full_name, User.email, User.role))))
    doctors = {d.user_id: d for d in db.scalars(select(Doctor)).unique()}
    return [{"id": u.id, "name": u.full_name, "email": u.email, "role": u.role, "is_active": u.is_active,
             "doctor_id": doctors[u.id].id if u.id in doctors else None,
             "approved": doctors[u.id].is_approved if u.id in doctors else None,
             "registration_no": doctors[u.id].registration_no if u.id in doctors else None}
            for u in db.scalars(Page(500).apply(db, response, query, limit, offset))]


@router.post("/users", status_code=201)
def add_staff(body: schemas.StaffIn, request: Request, admin: User = Depends(admin_only),
              db: Session = Depends(get_db)):
    """Staff accounts. The administrator never chooses or sees a password: the person sets it with the code."""
    if not permissions.enabled(body.role):
        raise HTTPException(422, "That module is switched off")
    user = User(email=body.email.lower(), full_name=body.full_name.strip(), role=body.role,
                password_hash=security.hash_password(secrets.token_urlsafe(32)))
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        raise HTTPException(409, "An account with this email already exists")
    security.audit(db, admin, "user.created", "user", user.id, request)
    db.commit()
    return {"id": user.id, "name": user.full_name, "code": security.make_reset_code(user), "minutes": 30}


@router.post("/doctors/{doctor_id}/approve")
def approve(doctor_id: int, request: Request, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    doctor = db.get(Doctor, doctor_id)
    if not doctor:
        raise HTTPException(404, "Doctor not found")
    doctor.is_approved = True
    notify(db, doctor.user_id, "Your doctor account has been approved")
    security.audit(db, admin, "doctor.approved", "doctor", doctor.id, request)
    db.commit()
    return {"ok": True}


@router.post("/users/{user_id}/active")
def set_active(user_id: int, body: schemas.ActiveIn, request: Request, admin: User = Depends(admin_only),
               db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(404, "User not found")
    if user.id == admin.id:
        raise HTTPException(409, "You cannot deactivate your own account")
    user.is_active = body.is_active
    user.token_version += 1
    security.audit(db, admin, "user.activated" if body.is_active else "user.deactivated", "user", user.id, request)
    db.commit()
    return {"ok": True}


@router.post("/users/{user_id}/reset-code")
def reset_code(user_id: int, request: Request, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    """There is no email service, so an administrator passes the link on after checking who is asking."""
    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise HTTPException(404, "User not found")
    if user.role == "admin":
        raise HTTPException(403, "Administrator passwords cannot be reset from here")
    notify(db, user.id, "An administrator created a password reset link for your account. "
                        "If you did not ask for it, tell the hospital.")
    security.audit(db, admin, "password.reset_issued", "user", user.id, request)
    db.commit()
    return {"code": security.make_reset_code(user), "minutes": 30}


@router.post("/departments", status_code=201)
def add_department(body: schemas.DepartmentIn, request: Request, admin: User = Depends(admin_only),
                   db: Session = Depends(get_db)):
    department = Department(**body.model_dump())
    db.add(department)
    try:
        db.flush()
    except IntegrityError:
        raise HTTPException(409, "A department with this name already exists")
    security.audit(db, admin, "department.created", "department", department.id, request)
    db.commit()
    return {"id": department.id}


@router.put("/departments/{department_id}")
def edit_department(department_id: int, body: schemas.DepartmentIn, request: Request,
                    admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    department = db.get(Department, department_id)
    if not department:
        raise HTTPException(404, "Department not found")
    department.name, department.description = body.name, body.description
    try:
        db.flush()
    except IntegrityError:
        raise HTTPException(409, "A department with this name already exists")
    security.audit(db, admin, "department.updated", "department", department_id, request)
    db.commit()
    return {"ok": True}


@router.delete("/departments/{department_id}")
def delete_department(department_id: int, request: Request, admin: User = Depends(admin_only),
                      db: Session = Depends(get_db)):
    department = db.get(Department, department_id)
    if not department:
        raise HTTPException(404, "Department not found")
    used = db.scalar(select(func.count()).select_from(Doctor).where(Doctor.department_id == department_id))
    used += db.scalar(select(func.count()).select_from(Visit).where(Visit.department_id == department_id))
    if used:
        raise HTTPException(409, "This department has doctors or visits, so it cannot be removed")
    db.delete(department)
    security.audit(db, admin, "department.deleted", "department", department_id, request)
    db.commit()
    return {"ok": True}


@router.get("/appointments")
def upcoming(db: Session = Depends(get_db)):
    """Booked appointments from today, so that one can be cancelled. The reason is not shown."""
    start = datetime.combine(datetime.now(tz()).date(), datetime.min.time(), tz())
    rows = db.scalars(select(Appointment).where(Appointment.status == "booked", Appointment.starts_at >= start)
                      .order_by(Appointment.starts_at).limit(200)).unique()
    return [{"id": a.id, "starts_at": a.starts_at, "patient": a.patient.user.full_name,
             "doctor": a.doctor.user.full_name} for a in rows]


@router.get("/governance")
def ai_governance(db: Session = Depends(get_db)):
    """Counts and timings only: no question, answer or record text."""
    return governance.report(db)


@router.get("/audit")
def audit_log(response: Response, limit: int | None = None, offset: int = 0, db: Session = Depends(get_db)):
    query = select(AuditLog, User.full_name).outerjoin(User, User.id == AuditLog.actor_id).order_by(AuditLog.id.desc())
    rows = db.execute(Page(100).apply(db, response, query, limit, offset))
    return [{"id": a.id, "at": a.created_at, "actor": name, "action": a.action, "entity": a.entity,
             "entity_id": a.entity_id, "ip": a.ip} for a, name in rows]

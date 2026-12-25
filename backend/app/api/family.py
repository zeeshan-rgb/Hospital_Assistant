from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import schemas, security
from ..db import get_db
from ..models import Appointment, CareGrant, Patient, User
from ..permissions import enabled
from ..services import billing, care, family
from ..services.appointments import notify

router = APIRouter(tags=["family"])
caregiver = security.require("family.view")


@router.get("/caregivers")
def mine(patient: Patient = Depends(security.current_patient), db: Session = Depends(get_db)):
    return family.grants(db, patient.id)


@router.post("/caregivers", status_code=201,
             dependencies=[Depends(security.rate_limit("caregiver", 10, 600, per_user=True))])
def grant(body: schemas.CareGrantIn, request: Request, patient: Patient = Depends(security.current_patient),
          db: Session = Depends(get_db)):
    if not enabled("caregiver"):
        raise HTTPException(404, "This module is switched off")
    person = db.scalar(select(User).where(User.email == body.email.lower(), User.role == "caregiver", User.is_active))
    if not person:
        raise HTTPException(404, "There is no caregiver account with that email")
    now = datetime.now(timezone.utc)
    for old in db.scalars(family.active(CareGrant.patient_id == patient.id, CareGrant.caregiver_id == person.id)):
        old.revoked_at = now  # one live grant for each carer: the new one replaces it
    row = CareGrant(patient_id=patient.id, caregiver_id=person.id, scopes=sorted(set(body.scopes)),
                    expires_at=now + timedelta(days=body.days))
    db.add(row)
    db.flush()
    notify(db, person.id, f"{patient.user.full_name} has shared some information with you")
    security.audit(db, patient.user, "caregiver.granted", "care_grant", row.id, request)
    db.commit()
    return {"id": row.id}


@router.post("/caregivers/{grant_id}/revoke")
def revoke(grant_id: int, request: Request, patient: Patient = Depends(security.current_patient),
           db: Session = Depends(get_db)):
    row = db.get(CareGrant, grant_id)
    if not row or row.patient_id != patient.id:
        raise HTTPException(404, "Not found")
    row.revoked_at = row.revoked_at or datetime.now(timezone.utc)
    security.audit(db, patient.user, "caregiver.revoked", "care_grant", row.id, request)
    db.commit()
    return {"ok": True}


@router.get("/family")
def people(user: User = Depends(caregiver), db: Session = Depends(get_db)):
    rows = db.scalars(family.active(CareGrant.caregiver_id == user.id).order_by(CareGrant.id))
    return [{"patient_id": g.patient_id, "name": db.get(Patient, g.patient_id).user.full_name, "scopes": g.scopes,
             "expires_at": g.expires_at} for g in rows]


@router.get("/family/{patient_id}")
def shared(patient_id: int, request: Request, user: User = Depends(caregiver), db: Session = Depends(get_db)):
    """Only the parts the patient ticked. Appointment reasons and clinical notes are never included."""
    row = db.scalar(family.active(CareGrant.caregiver_id == user.id, CareGrant.patient_id == patient_id))
    if not row:
        raise HTTPException(404, "Nothing is shared with you for this person")
    out: dict = {"name": db.get(Patient, patient_id).user.full_name, "scopes": row.scopes}
    if "appointments" in row.scopes:
        out["appointments"] = [
            {"id": a.id, "starts_at": a.starts_at, "doctor": a.doctor.user.full_name, "status": a.status}
            for a in db.scalars(select(Appointment).where(Appointment.patient_id == patient_id)
                                .order_by(Appointment.starts_at.desc()).limit(20)).unique()]
    if "care" in row.scopes:
        out["care"] = care.summary(db, patient_id)
    if "bills" in row.scopes:
        out["bills"] = billing.patient_bills(db, patient_id)
    security.audit(db, user, "caregiver.viewed", "patient", patient_id, request)
    db.commit()
    return out

"""The same test across a patient's own reports, side by side. Values are listed, never judged."""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import security
from ..db import get_db
from ..models import Doctor, MedicalRecord, Patient
from .common import has_consent, require_relationship

router = APIRouter(tags=["comparison"])


def history(db: Session, patient_id: int) -> list[dict]:
    series: dict[tuple[str, str], dict] = {}
    for record in db.scalars(select(MedicalRecord).where(MedicalRecord.patient_id == patient_id)
                             .order_by(MedicalRecord.uploaded_at, MedicalRecord.id)):
        for test in record.extracted.get("tests", []):
            name, unit = test["name"].strip(), (test.get("unit") or "").strip()
            row = series.setdefault((name.lower(), unit.lower()), {"name": name, "unit": unit, "values": []})
            review = test.get("review") or {}
            row["values"].append({
                "record_id": record.id, "title": record.title, "uploaded_at": record.uploaded_at,
                "page": test["page"], "reference_range": test.get("reference_range"),
                "value": review.get("value") or test["value"], "checked": review.get("status")})
    return sorted((r for r in series.values() if len({v["record_id"] for v in r["values"]}) > 1),
                  key=lambda r: r["name"].lower())


@router.get("/comparison")
def own(patient: Patient = Depends(security.current_patient), db: Session = Depends(get_db)):
    return history(db, patient.id)


@router.get("/doctor/patients/{patient_id}/comparison")
def shared(patient_id: int, request: Request, doctor: Doctor = Depends(security.current_doctor),
           db: Session = Depends(get_db)):
    require_relationship(db, doctor.id, patient_id)
    if not has_consent(db, doctor.id, patient_id, "records"):
        raise HTTPException(403, "The patient has not shared reports with you")
    security.audit(db, doctor.user, "records.compared", "patient", patient_id, request)
    db.commit()
    return history(db, patient_id)

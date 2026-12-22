import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import security
from ..ai import safety
from ..ai.retrieval import retrieve
from ..config import get_settings
from ..db import get_db
from ..models import Doctor, MedicalRecord, Patient, User
from ..services import reports
from .common import has_consent, has_relationship, record_out

router = APIRouter(prefix="/records", tags=["records"])


def readable(db: Session, user: User, record_id: int) -> MedicalRecord:
    """Owner, or an approved doctor who has both an appointment and the patient's consent."""
    record = db.get(MedicalRecord, record_id)
    allowed = False
    if record and user.role == "patient":
        allowed = db.scalar(select(Patient.id).where(Patient.user_id == user.id)) == record.patient_id
    elif record and user.role == "doctor":
        doctor = db.scalar(select(Doctor).where(Doctor.user_id == user.id, Doctor.is_approved))
        allowed = bool(doctor) and has_relationship(db, doctor.id, record.patient_id) \
            and has_consent(db, doctor.id, record.patient_id, "records")
    if not allowed:
        raise HTTPException(404, "Record not found")
    return record


@router.get("")
def list_records(patient: Patient = Depends(security.current_patient), db: Session = Depends(get_db)):
    rows = db.scalars(select(MedicalRecord).where(MedicalRecord.patient_id == patient.id)
                      .order_by(MedicalRecord.uploaded_at.desc()))
    return [record_out(r) for r in rows]


@router.post("", status_code=201, dependencies=[Depends(security.rate_limit("upload", 20, 600, per_user=True))])
def upload(file: UploadFile, request: Request, patient: Patient = Depends(security.current_patient),
           db: Session = Depends(get_db)):
    s = get_settings()
    data = file.file.read(s.max_upload_mb * 1024 * 1024 + 1)
    with reports.open_pdf(data) as doc:
        status, extracted = reports.extract(doc)
        pages = doc.page_count
    # The client's file name is only a label; the path on disk is generated here.
    stored = f"{uuid.uuid4().hex}.pdf"
    s.storage_dir.mkdir(parents=True, exist_ok=True)
    (s.storage_dir / stored).write_bytes(data)
    record = MedicalRecord(patient_id=patient.id, title=(file.filename or "report.pdf")[:200], stored_name=stored,
                           size_bytes=len(data), page_count=pages, status=status, extracted=extracted)
    db.add(record)
    db.flush()
    security.audit(db, patient.user, "record.uploaded", "record", record.id, request)
    db.commit()
    return record_out(record)


@router.get("/{record_id}")
def get_record(record_id: int, request: Request, user: User = Depends(security.current_user),
               db: Session = Depends(get_db)):
    record = readable(db, user, record_id)
    security.audit(db, user, "record.viewed", "record", record.id, request)
    db.commit()
    return record_out(record)


@router.get("/{record_id}/file")
def get_file(record_id: int, request: Request, user: User = Depends(security.current_user),
             db: Session = Depends(get_db)):
    record = readable(db, user, record_id)
    security.audit(db, user, "record.downloaded", "record", record.id, request)
    db.commit()
    return FileResponse(get_settings().storage_dir / record.stored_name, media_type="application/pdf",
                        content_disposition_type="inline",
                        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"})


@router.get("/{record_id}/explain")
def explain(record_id: int, user: User = Depends(security.current_user), db: Session = Depends(get_db)):
    """What each test name means, from the knowledge base. No judgement about the value."""
    record = readable(db, user, record_id)
    items = []
    for test in record.extracted.get("tests", [])[:40]:
        found = retrieve(db, test["name"], limit=1)
        items.append({"name": test["name"], "value": test["value"], "unit": test["unit"],
                      "reference_range": test["reference_range"], "confidence": test["confidence"],
                      "explanation": found[0].text if found else None,
                      "reference": found[0].reference() if found else None})
    return {"items": items, "warnings": record.extracted.get("warnings", []),
            "notice": safety.MESSAGES["notice"]["en"] + " Only your doctor can say what these values mean for you."}


@router.delete("/{record_id}")
def delete_record(record_id: int, request: Request, patient: Patient = Depends(security.current_patient),
                  db: Session = Depends(get_db)):
    record = db.get(MedicalRecord, record_id)
    if not record or record.patient_id != patient.id:
        raise HTTPException(404, "Record not found")
    path = get_settings().storage_dir / record.stored_name
    db.delete(record)
    security.audit(db, patient.user, "record.deleted", "record", record_id, request)
    db.commit()
    path.unlink(missing_ok=True)
    return {"ok": True}

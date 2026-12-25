from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .. import schemas, security
from ..config import get_settings
from ..db import get_db
from ..models import (
    AIMessage,
    AISession,
    Appointment,
    Consent,
    Consultation,
    ConsultationDraft,
    Doctor,
    Handover,
    MedicalRecord,
    MedicationReminder,
    Notification,
    Patient,
    Prescription,
    User,
    Visit,
)
from ..services import billing, care, family, fhir, visits
from ..services.appointments import tz
from .common import appointment_out, consultation_out, doctor_out, record_out

router = APIRouter(tags=["patient"])


def profile_out(p: Patient) -> dict:
    return {"full_name": p.user.full_name, "email": p.user.email, "date_of_birth": p.date_of_birth,
            "gender": p.gender, "phone": p.phone, "preferred_language": p.preferred_language}


@router.get("/profile")
def profile(patient: Patient = Depends(security.current_patient)):
    return profile_out(patient)


@router.put("/profile")
def update_profile(body: schemas.PatientProfile, patient: Patient = Depends(security.current_patient),
                   db: Session = Depends(get_db)):
    patient.user.full_name = body.full_name
    for field in ("date_of_birth", "gender", "phone", "preferred_language"):
        setattr(patient, field, getattr(body, field))
    db.commit()
    return profile_out(patient)


def my_consultations(db: Session, patient_id: int) -> list[Consultation]:
    return list(db.scalars(select(Consultation).join(Appointment).where(Appointment.patient_id == patient_id)
                           .order_by(Appointment.starts_at.desc())).unique())


@router.get("/consultations")
def consultations(patient: Patient = Depends(security.current_patient), db: Session = Depends(get_db)):
    return [consultation_out(c, include_notes=False) for c in my_consultations(db, patient.id)]


@router.get("/reminders")
def reminders(patient: Patient = Depends(security.current_patient), db: Session = Depends(get_db)):
    """Today's reminders, taken only from a doctor's prescriptions."""
    today = datetime.now(tz()).date()
    rows = db.execute(select(MedicationReminder, Prescription).join(
        Prescription, Prescription.id == MedicationReminder.prescription_id).where(
        MedicationReminder.patient_id == patient.id, MedicationReminder.active,
        Prescription.start_date <= today, Prescription.end_date >= today)
        .order_by(MedicationReminder.time_of_day))
    return [{"id": r.id, "time": r.time_of_day, "medication": p.medication, "dosage": p.dosage,
             "instructions": p.instructions, "until": p.end_date} for r, p in rows]


@router.get("/care")
def my_care(patient: Patient = Depends(security.current_patient), db: Session = Depends(get_db)):
    """Tests, referrals, discharge summaries and medicines given. Results appear only once verified."""
    return care.summary(db, patient.id)


@router.get("/bills")
def bills(patient: Patient = Depends(security.current_patient), db: Session = Depends(get_db)):
    return billing.patient_bills(db, patient.id)


@router.get("/timeline")
def timeline(patient: Patient = Depends(security.current_patient), db: Session = Depends(get_db)):
    """Everything that happened with this patient, newest first. Each entry says where it came from."""
    def event(key, at, kind, title, detail, source, href):
        return {"key": f"{kind}-{key}", "at": at, "type": kind, "title": title, "detail": detail,
                "source": source, "href": href}

    events = [event(a.id, a.starts_at, "appointment", f"Appointment with {a.doctor.user.full_name}",
                    " · ".join(filter(None, [a.status, a.reason])), "Hospital booking system", "/patient/appointments")
              for a in db.scalars(select(Appointment).where(Appointment.patient_id == patient.id)).unique()]
    events += [event(r.id, r.uploaded_at, "report", r.title, f"{r.page_count} page(s) uploaded",
                     "Uploaded by you", "/patient/records")
               for r in db.scalars(select(MedicalRecord).where(MedicalRecord.patient_id == patient.id))]
    for c in my_consultations(db, patient.id):
        doctor = c.appointment.doctor.user.full_name
        events.append(event(c.id, c.created_at, "consultation", f"Consultation with {doctor}", c.patient_summary,
                            f"Recorded by {doctor}", None))
    shared = db.execute(select(Handover, User.full_name).join(Doctor, Doctor.id == Handover.doctor_id)
                        .join(User, User.id == Doctor.user_id).where(Handover.patient_id == patient.id))
    events += [event(h.id, h.created_at, "summary", f"Visit summary sent to {name}", h.summary,
                     "Written by you", "/patient/prepare") for h, name in shared]
    return sorted(events, key=lambda e: e["at"], reverse=True)


@router.get("/care-team")
def care_team(patient: Patient = Depends(security.current_patient), db: Session = Depends(get_db)):
    """Doctors the patient has a current or past appointment with, and what each may read."""
    now = datetime.now(timezone.utc)
    visits: dict[int, list[Appointment]] = {}
    for a in db.scalars(select(Appointment).where(
            Appointment.patient_id == patient.id, Appointment.status != "cancelled")
            .order_by(Appointment.starts_at)).unique():
        visits.setdefault(a.doctor_id, []).append(a)
    shares = db.execute(select(Consent.doctor_id, Consent.purpose).where(
        Consent.patient_id == patient.id, Consent.revoked_at.is_(None))).all()
    team = [{**doctor_out(rows[0].doctor),
             "next_visit": next((a.starts_at for a in rows if a.status == "booked" and a.starts_at > now), None),
             "last_visit": next((a.starts_at for a in reversed(rows) if a.starts_at <= now), None),
             "shares": sorted(purpose for doctor_id, purpose in shares if doctor_id == rows[0].doctor_id)}
            for rows in visits.values()]
    return sorted(team, key=lambda d: d["name"])


@router.get("/consents")
def consents(patient: Patient = Depends(security.current_patient), db: Session = Depends(get_db)):
    rows = db.execute(select(Consent, User.full_name).join(Doctor, Doctor.id == Consent.doctor_id)
                      .join(User, User.id == Doctor.user_id).where(Consent.patient_id == patient.id)
                      .order_by(Consent.id.desc()))
    return [{"id": c.id, "doctor_id": c.doctor_id, "doctor": name, "purpose": c.purpose,
             "granted_at": c.granted_at, "revoked_at": c.revoked_at} for c, name in rows]


def grant(db: Session, patient: Patient, doctor_id: int, purpose: str, request: Request) -> Consent:
    doctor = db.get(Doctor, doctor_id)
    if not doctor or not doctor.is_approved:
        raise HTTPException(404, "Doctor not found")
    consent = db.scalar(select(Consent).where(Consent.patient_id == patient.id, Consent.doctor_id == doctor_id,
                                              Consent.purpose == purpose, Consent.revoked_at.is_(None)))
    if not consent:
        consent = Consent(patient_id=patient.id, doctor_id=doctor_id, purpose=purpose)
        db.add(consent)
        db.flush()
        security.audit(db, patient.user, "consent.granted", "consent", consent.id, request)
    return consent


@router.post("/consents", status_code=201)
def give_consent(body: schemas.ConsentIn, request: Request, patient: Patient = Depends(security.current_patient),
                 db: Session = Depends(get_db)):
    consent = grant(db, patient, body.doctor_id, body.purpose, request)
    db.commit()
    return {"id": consent.id}


@router.post("/consents/{consent_id}/revoke")
def revoke(consent_id: int, request: Request, patient: Patient = Depends(security.current_patient),
           db: Session = Depends(get_db)):
    consent = db.get(Consent, consent_id)
    if not consent or consent.patient_id != patient.id:
        raise HTTPException(404, "Consent not found")
    consent.revoked_at = consent.revoked_at or datetime.now(timezone.utc)
    # Unsigned drafts may hold what is being withdrawn, so they are discarded.
    visits = select(Appointment.id).where(Appointment.patient_id == patient.id,
                                          Appointment.doctor_id == consent.doctor_id)
    db.execute(delete(ConsultationDraft).where(ConsultationDraft.status == "draft",
                                               ConsultationDraft.appointment_id.in_(visits)))
    security.audit(db, patient.user, "consent.revoked", "consent", consent.id, request)
    db.commit()
    return {"ok": True}


@router.post("/handovers", status_code=201)
def handover(body: schemas.HandoverIn, request: Request, patient: Patient = Depends(security.current_patient),
             db: Session = Depends(get_db)):
    """Sending a summary is the patient's consent for this doctor to read it."""
    grant(db, patient, body.doctor_id, "handover", request)
    row = Handover(patient_id=patient.id, doctor_id=body.doctor_id, summary=body.summary)
    db.add(row)
    db.flush()
    security.audit(db, patient.user, "handover.shared", "handover", row.id, request)
    db.commit()
    return {"id": row.id}


@router.get("/export")
def export(request: Request, patient: Patient = Depends(security.current_patient), db: Session = Depends(get_db)):
    """A copy of the patient's data. PDF originals are downloaded from the records page."""
    sessions = db.scalars(select(AISession).where(AISession.patient_id == patient.id)).all()
    data = {
        "profile": profile_out(patient),
        "appointments": [appointment_out(a) for a in db.scalars(
            select(Appointment).where(Appointment.patient_id == patient.id)).unique()],
        "consultations": [consultation_out(c, False) for c in my_consultations(db, patient.id)],
        "records": [record_out(r) for r in db.scalars(
            select(MedicalRecord).where(MedicalRecord.patient_id == patient.id))],
        "conversations": [{"title": s.title, "messages": [
            {"role": m.role, "content": m.content} for m in db.scalars(
                select(AIMessage).where(AIMessage.session_id == s.id).order_by(AIMessage.id))]} for s in sessions],
        "consents": consents(patient, db),
        "care": care.summary(db, patient.id),
        "bills": billing.patient_bills(db, patient.id),
        "admissions": care.admissions_of(db, patient.id),
        "caregivers": family.grants(db, patient.id),
        "visits": [{"date": v.day, "token": visits.label(v), "stage": v.stage,
                    "observations": visits.observations(db, v.id)}
                   for v in db.scalars(select(Visit).join(Visit.appointment)
                                       .where(Appointment.patient_id == patient.id).order_by(Visit.id)).unique()],
    }
    security.audit(db, patient.user, "data.exported", "patient", patient.id, request)
    db.commit()
    return data


@router.get("/export/fhir")
def export_fhir(request: Request, patient: Patient = Depends(security.current_patient), db: Session = Depends(get_db)):
    data = fhir.bundle(
        patient, db.scalars(select(Appointment).where(Appointment.patient_id == patient.id)).unique(),
        db.scalars(select(MedicalRecord).where(MedicalRecord.patient_id == patient.id)))
    security.audit(db, patient.user, "data.exported_fhir", "patient", patient.id, request)
    db.commit()
    return data


@router.delete("/account")
def delete_account(request: Request, response: Response, patient: Patient = Depends(security.current_patient),
                   db: Session = Depends(get_db)):
    """Removes the account and everything linked to it. A real hospital would have retention duties."""
    files = db.scalars(select(MedicalRecord.stored_name).where(MedicalRecord.patient_id == patient.id)).all()
    security.audit(db, None, "account.deleted", "patient", patient.id, request)
    db.execute(delete(User).where(User.id == patient.user_id))  # cascades in the database
    db.commit()
    for name in files:
        (get_settings().storage_dir / name).unlink(missing_ok=True)
    response.delete_cookie(security.COOKIE, path="/")
    return {"ok": True}


@router.get("/notifications")
def notifications(user: User = Depends(security.current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Notification).where(Notification.user_id == user.id)
                      .order_by(Notification.id.desc()).limit(50))
    return [{"id": n.id, "message": n.message, "is_read": n.is_read, "created_at": n.created_at} for n in rows]


@router.post("/notifications/read")
def mark_read(user: User = Depends(security.current_user), db: Session = Depends(get_db)):
    for n in db.scalars(select(Notification).where(Notification.user_id == user.id, ~Notification.is_read)):
        n.is_read = True
    db.commit()
    return {"ok": True}

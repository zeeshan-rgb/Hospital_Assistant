from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import schemas, security
from ..ai import agents
from ..ai.llm import LLMError, get_llm
from ..db import get_db
from ..models import (
    Appointment,
    Availability,
    Consultation,
    ConsultationDraft,
    Department,
    Doctor,
    Handover,
    MedicalRecord,
    MedicationReminder,
    Patient,
    Prescription,
    Visit,
)
from ..services import brief, care, visits
from ..services.appointments import notify, tz
from .common import appointment_out, consultation_out, doctor_out, has_consent, record_out, require_relationship

router = APIRouter(prefix="/doctor", tags=["doctor"])


@router.get("/profile")
def profile(doctor: Doctor = Depends(security.current_doctor)):
    return doctor_out(doctor)


@router.put("/profile")
def update_profile(body: schemas.DoctorProfile, doctor: Doctor = Depends(security.current_doctor),
                   db: Session = Depends(get_db)):
    if body.department_id and not db.get(Department, body.department_id):
        raise HTTPException(422, "Unknown department")
    doctor.specialization, doctor.bio, doctor.department_id = body.specialization, body.bio, body.department_id
    db.commit()
    db.refresh(doctor)
    return doctor_out(doctor)


@router.get("/availability")
def availability(doctor: Doctor = Depends(security.current_doctor), db: Session = Depends(get_db)):
    rows = db.scalars(select(Availability).where(Availability.doctor_id == doctor.id)
                      .order_by(Availability.weekday, Availability.start_time))
    return [{"weekday": w.weekday, "start_time": w.start_time, "end_time": w.end_time,
             "slot_minutes": w.slot_minutes} for w in rows]


@router.put("/availability")
def set_availability(windows: list[schemas.Window], doctor: Doctor = Depends(security.current_doctor),
                     db: Session = Depends(get_db)):
    """Replaces the weekly schedule. Existing appointments are kept."""
    ordered = sorted(windows, key=lambda w: (w.weekday, w.start_time))
    if any(a.weekday == b.weekday and b.start_time < a.end_time for a, b in zip(ordered, ordered[1:], strict=False)):
        raise HTTPException(422, "Schedule windows on the same day must not overlap")
    db.execute(delete(Availability).where(Availability.doctor_id == doctor.id))
    db.add_all(Availability(doctor_id=doctor.id, **w.model_dump()) for w in ordered)
    db.commit()
    return availability(doctor, db)


@router.get("/patients")
def patients(doctor: Doctor = Depends(security.current_doctor), db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    visits: dict[int, list[Appointment]] = {}
    for appt in db.scalars(select(Appointment).where(
            Appointment.doctor_id == doctor.id, Appointment.status != "cancelled")
            .order_by(Appointment.starts_at)).unique():
        visits.setdefault(appt.patient_id, []).append(appt)
    rows = [{"id": patient_id, "name": own[0].patient.user.full_name,
             "next_visit": next((a.starts_at for a in own if a.status == "booked" and a.starts_at > now), None),
             "last_visit": next((a.starts_at for a in reversed(own) if a.starts_at <= now), None)}
            for patient_id, own in visits.items()]
    return sorted(rows, key=lambda r: r["name"])


@router.get("/queue")
def queue(doctor: Doctor = Depends(security.current_doctor), db: Session = Depends(get_db)):
    """What needs attention: today's list, past visits with no consultation yet, and what is next."""
    now = datetime.now(timezone.utc)
    start = datetime.combine(now.astimezone(tz()).date(), datetime.min.time(), tz())
    mine = select(Appointment).where(Appointment.doctor_id == doctor.id)

    def run(query):
        return [appointment_out(a) for a in db.scalars(query).unique()]

    return {
        "today": run(mine.where(Appointment.status != "cancelled", Appointment.starts_at >= start,
                                Appointment.starts_at < start + timedelta(days=1)).order_by(Appointment.starts_at)),
        "awaiting_note": run(mine.where(Appointment.status == "booked", Appointment.starts_at < now)
                             .order_by(Appointment.starts_at.desc()).limit(20)),
        "next": run(mine.where(Appointment.status == "booked", Appointment.starts_at >= now)
                    .order_by(Appointment.starts_at).limit(5)),
    }


@router.get("/visits")
def waiting(doctor: Doctor = Depends(security.current_doctor), db: Session = Depends(get_db)):
    """Today's patients who have arrived, in token order."""
    return [{"visit_id": v.id, "appointment_id": v.appointment_id, "token": visits.label(v), "stage": v.stage,
             "patient_id": v.appointment.patient_id, "patient": v.appointment.patient.user.full_name}
            for v in visits.today(db) if v.appointment.doctor_id == doctor.id and v.stage in visits.OPEN]


def own_arrival(db: Session, doctor: Doctor, visit_id: int) -> Visit:
    visit = db.get(Visit, visit_id)
    if not visit or visit.appointment.doctor_id != doctor.id:
        raise HTTPException(404, "Visit not found")
    return visit


@router.post("/visits/{visit_id}/call")
def call_in(visit_id: int, request: Request, doctor: Doctor = Depends(security.current_doctor),
            db: Session = Depends(get_db)):
    visit = own_arrival(db, doctor, visit_id)
    visits.move(db, visit, "consultation", doctor.user)
    notify(db, visit.appointment.patient.user_id,
           f"Token {visits.label(visit)}: {doctor.user.full_name} is ready for you")
    security.audit(db, doctor.user, "visit.called", "visit", visit.id, request)
    db.commit()
    return {"ok": True}


@router.post("/visits/{visit_id}/return")
def send_back(visit_id: int, request: Request, doctor: Doctor = Depends(security.current_doctor),
              db: Session = Depends(get_db)):
    """The patient goes back to the waiting room, for example until a result is in."""
    visit = own_arrival(db, doctor, visit_id)
    visits.move(db, visit, "waiting", doctor.user)
    security.audit(db, doctor.user, "visit.returned", "visit", visit.id, request)
    db.commit()
    return {"ok": True}


def draft_for(db: Session, appointment_id: int) -> ConsultationDraft | None:
    return db.scalar(select(ConsultationDraft).where(ConsultationDraft.appointment_id == appointment_id))


def own_visit(db: Session, doctor: Doctor, appointment_id: int) -> Appointment:
    appt = db.get(Appointment, appointment_id)
    if not appt or appt.doctor_id != doctor.id or appt.status == "cancelled":
        raise HTTPException(404, "Appointment not found")
    return appt


def open_visit(db: Session, doctor: Doctor, appointment_id: int) -> Appointment:
    appt = own_visit(db, doctor, appointment_id)
    if appt.status != "booked":
        raise HTTPException(409, "This appointment is already closed")
    return appt


def draft_out(d: ConsultationDraft | None) -> dict | None:
    return d and {"notes": d.notes, "patient_summary": d.patient_summary, "origin": d.origin,
                  "status": d.status, "updated_at": d.updated_at}


def ai_blocker(db: Session, appt: Appointment) -> str:
    """Why AI drafting is unavailable, or an empty string when it may be used."""
    if not get_llm():
        return "No language model is configured."
    if not has_consent(db, appt.doctor_id, appt.patient_id, "ai"):
        return "The patient has not allowed AI-assisted summaries."
    return ""


@router.get("/appointments/{appointment_id}/workspace")
def workspace(appointment_id: int, request: Request, doctor: Doctor = Depends(security.current_doctor),
              db: Session = Depends(get_db)):
    appt = own_visit(db, doctor, appointment_id)
    security.audit(db, doctor.user, "patient.viewed", "patient", appt.patient_id, request)
    db.commit()
    visit = visits.of_appointment(db, appt.id)
    return {"appointment": appointment_out(appt), "brief": brief.build(db, appt),
            "observations": visits.observations(db, visit.id) if visit else [],
            "orders": care.orders(db, appt.patient_id, doctor.id),
            "admission": care.admission(db, appt.id),
            "referrals": care.referrals(db, appt.patient_id, doctor.id),
            "discharge": next(iter(care.discharges(db, appt.patient_id, appointment_id=appt.id)), None),
            "draft": draft_out(draft_for(db, appt.id)), "ai_blocker": ai_blocker(db, appt)}


def store_draft(db: Session, appointment_id: int, notes: str, patient_summary: str, origin: str | None):
    draft = draft_for(db, appointment_id)
    if not draft:
        draft = ConsultationDraft(appointment_id=appointment_id, origin=origin or "doctor")
        db.add(draft)
    draft.notes, draft.patient_summary = notes, patient_summary
    draft.origin = origin or draft.origin  # editing an AI draft does not make it any less AI-started
    return draft


@router.post("/appointments/{appointment_id}/draft",
             dependencies=[Depends(security.rate_limit("draft", 20, 600, per_user=True))])
def start_draft(appointment_id: int, body: schemas.DraftRequest, request: Request,
                doctor: Doctor = Depends(security.current_doctor), db: Session = Depends(get_db)):
    appt = open_visit(db, doctor, appointment_id)
    summary = brief.build(db, appt)
    notes, origin, warning = brief.template_notes(summary), "template", ""
    if body.use_ai:
        if blocker := ai_blocker(db, appt):
            raise HTTPException(409, blocker)
        source = brief.material(summary, appt.patient.user.full_name)
        security.audit(db, doctor.user, "draft.ai_requested", "appointment", appt.id, request)
        db.commit()  # recorded even if the model then fails
        llm = get_llm()
        with agents.observed(db, llm, "drafting", "draft") as run:
            try:
                written = brief.ai_notes(summary, source, llm.draft(source))
                run.outcome = "answer" if written else "abstain"
            except LLMError:
                written = None
        if written:
            notes, origin = written, "ai"
        else:
            warning = "The AI draft could not be verified, so this draft was compiled from the records instead."
    draft = store_draft(db, appt.id, notes[:5000], "", origin)
    db.commit()
    return {**draft_out(draft), "warning": warning}


@router.put("/appointments/{appointment_id}/draft")
def save_draft(appointment_id: int, body: schemas.DraftIn, doctor: Doctor = Depends(security.current_doctor),
               db: Session = Depends(get_db)):
    appt = open_visit(db, doctor, appointment_id)
    draft = store_draft(db, appt.id, body.notes, body.patient_summary, None)
    db.commit()
    return draft_out(draft)


@router.get("/patients/{patient_id}")
def patient_history(patient_id: int, request: Request, doctor: Doctor = Depends(security.current_doctor),
                    db: Session = Depends(get_db)):
    require_relationship(db, doctor.id, patient_id)
    patient = db.get(Patient, patient_id)
    share_records = has_consent(db, doctor.id, patient_id, "records")
    share_handover = has_consent(db, doctor.id, patient_id, "handover")
    mine = (Appointment.doctor_id == doctor.id, Appointment.patient_id == patient_id)
    out = {
        "id": patient.id, "name": patient.user.full_name, "date_of_birth": patient.date_of_birth,
        "gender": patient.gender,
        "appointments": [appointment_out(a) for a in db.scalars(
            select(Appointment).where(*mine).order_by(Appointment.starts_at.desc())).unique()],
        "consultations": [consultation_out(c, True) for c in db.scalars(
            select(Consultation).join(Appointment).where(*mine).order_by(Consultation.id.desc())).unique()],
        "records_shared": share_records,
        "records": [record_out(r) for r in db.scalars(select(MedicalRecord).where(
            MedicalRecord.patient_id == patient_id))] if share_records else [],
        "handovers": [{"id": h.id, "summary": h.summary, "created_at": h.created_at} for h in db.scalars(
            select(Handover).where(Handover.patient_id == patient_id, Handover.doctor_id == doctor.id)
            .order_by(Handover.id.desc()))] if share_handover else [],
    }
    security.audit(db, doctor.user, "patient.viewed", "patient", patient_id, request)
    db.commit()
    return out


@router.post("/appointments/{appointment_id}/consultation", status_code=201)
def consult(appointment_id: int, body: schemas.ConsultationIn, request: Request,
            doctor: Doctor = Depends(security.current_doctor), db: Session = Depends(get_db)):
    appt = db.get(Appointment, appointment_id)
    if not appt or appt.doctor_id != doctor.id:
        raise HTTPException(404, "Appointment not found")
    if appt.status != "booked":
        raise HTTPException(409, "This appointment is already closed")
    # Fifteen minutes of grace allows a consultation that starts early; a patient who has been called in is here.
    visit = visits.of_appointment(db, appt.id)
    called_in = visit is not None and visit.stage == "consultation"
    if not called_in and appt.starts_at > datetime.now(timezone.utc) + timedelta(minutes=15):
        raise HTTPException(409, "A consultation cannot be recorded before the appointment time")
    draft = draft_for(db, appt.id)
    if draft and draft.origin == "ai" and not body.reviewed:
        raise HTTPException(409, "Confirm that you have reviewed the AI draft before saving it")
    if body.follow_up_on and body.follow_up_on < datetime.now(tz()).date():
        raise HTTPException(422, "The follow-up date is in the past")
    consultation = Consultation(appointment_id=appt.id, notes=body.notes, patient_summary=body.patient_summary,
                                follow_up_on=body.follow_up_on)
    db.add(consultation)
    try:
        db.flush()
    except IntegrityError:  # another request saved this appointment's consultation first
        db.rollback()
        raise HTTPException(409, "This appointment is already closed")
    for item in body.prescriptions:
        prescription = Prescription(consultation_id=consultation.id, **item.model_dump(exclude={"times"}))
        db.add(prescription)
        db.flush()
        db.add_all(MedicationReminder(prescription_id=prescription.id, patient_id=appt.patient_id, time_of_day=t)
                   for t in sorted(set(item.times)))
    appt.status = "completed"
    if visit:
        visits.close(db, visit, doctor.user)
    if draft:
        draft.notes, draft.patient_summary, draft.status = body.notes, body.patient_summary, "approved"
    notify(db, appt.patient.user_id, f"Your consultation summary from {doctor.user.full_name} is ready")
    security.audit(db, doctor.user, "consultation.recorded", "consultation", consultation.id, request)
    db.commit()
    return {"id": consultation.id}

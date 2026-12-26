"""A transcript becomes a proposed note. Nothing enters the record until the doctor approves it,
and approving only fills the unsigned consultation draft; signing stays a separate step."""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import schemas, security
from ..ai import agents
from ..ai.llm import LLMError, get_llm
from ..db import get_db
from ..models import Doctor, ScribeNote
from ..services import scribe
from .common import has_consent
from .doctor import open_visit, own_visit, store_draft

router = APIRouter(prefix="/doctor/appointments/{appointment_id}/scribe", tags=["scribe"],
                   dependencies=[Depends(security.current_doctor)])


def note_of(db: Session, appointment_id: int) -> ScribeNote | None:
    return db.scalar(select(ScribeNote).where(ScribeNote.appointment_id == appointment_id))


def out(note: ScribeNote | None) -> dict | None:
    return note and {"transcript": note.transcript, "notes": note.notes, "patient_summary": note.patient_summary,
                     "origin": note.origin, "status": note.status}


def consented(db: Session, appt) -> None:
    if not has_consent(db, appt.doctor_id, appt.patient_id, "scribe"):
        raise HTTPException(409, "The patient has not agreed to the consultation being transcribed")


@router.get("")
def read(appointment_id: int, doctor: Doctor = Depends(security.current_doctor), db: Session = Depends(get_db)):
    appt = own_visit(db, doctor, appointment_id)
    return {"consent": has_consent(db, doctor.id, appt.patient_id, "scribe"),
            "note": out(note_of(db, appt.id)), "sample": scribe.SAMPLE}


@router.post("", status_code=201, dependencies=[Depends(security.rate_limit("draft", 20, 600, per_user=True))])
def draft(appointment_id: int, body: schemas.ScribeIn, request: Request,
          doctor: Doctor = Depends(security.current_doctor), db: Session = Depends(get_db)):
    appt = open_visit(db, doctor, appointment_id)
    consented(db, appt)
    notes, summary, origin, warning = *scribe.template(body.transcript), "template", ""
    if body.use_ai:
        llm = get_llm()
        if not llm:
            raise HTTPException(409, "No language model is configured.")
        if not has_consent(db, doctor.id, appt.patient_id, "ai"):
            raise HTTPException(409, "The patient has not allowed AI-assisted summaries.")
        security.audit(db, doctor.user, "scribe.ai_requested", "appointment", appt.id, request)
        db.commit()
        cleaned = body.transcript.replace(appt.patient.user.full_name, "the patient")
        with agents.observed(db, llm, "scribe", "scribe") as run:
            try:
                written = scribe.verified(cleaned, llm.scribe(cleaned))
                run.outcome = "answer" if written else "abstain"
            except LLMError:
                written = None
        if written:
            notes, summary, origin = *written, "ai"
        else:
            warning = "The AI draft could not be verified, so the transcript was sorted by speaker instead."
    note = note_of(db, appt.id)
    if not note:
        note = ScribeNote(appointment_id=appt.id)
        db.add(note)
    note.transcript, note.notes, note.patient_summary = body.transcript, notes[:5000], summary[:3000]
    note.origin, note.status = origin, "draft"
    security.audit(db, doctor.user, "scribe.drafted", "appointment", appt.id, request)
    db.commit()
    return {**out(note), "warning": warning}


@router.post("/approve")
def approve(appointment_id: int, body: schemas.DraftIn, request: Request,
            doctor: Doctor = Depends(security.current_doctor), db: Session = Depends(get_db)):
    appt = open_visit(db, doctor, appointment_id)
    consented(db, appt)  # it may have been withdrawn since the draft
    note = note_of(db, appt.id)
    if not note or note.status != "draft":
        raise HTTPException(409, "There is no scribe draft waiting for approval")
    note.notes, note.patient_summary, note.status = body.notes, body.patient_summary, "approved"
    store_draft(db, appt.id, body.notes, body.patient_summary, "ai" if note.origin == "ai" else None)
    security.audit(db, doctor.user, "scribe.approved", "appointment", appt.id, request)
    db.commit()
    return {"ok": True}


@router.delete("")
def discard(appointment_id: int, request: Request, doctor: Doctor = Depends(security.current_doctor),
            db: Session = Depends(get_db)):
    appt = own_visit(db, doctor, appointment_id)
    if note := note_of(db, appt.id):
        db.delete(note)
        security.audit(db, doctor.user, "scribe.discarded", "appointment", appt.id, request)
        db.commit()
    return {"ok": True}

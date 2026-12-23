from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from .. import schemas, security
from ..ai import assistant, safety, tools
from ..ai.llm import get_llm
from ..db import get_db
from ..models import AIMessage, AISession, Patient

router = APIRouter(prefix="/assistant", tags=["assistant"])
limited = [Depends(security.rate_limit("assistant", 30, 60, per_user=True))]


def own(db: Session, patient: Patient, session_id: int) -> AISession:
    session = db.get(AISession, session_id)
    if not session or session.patient_id != patient.id:
        raise HTTPException(404, "Conversation not found")
    return session


def messages(db: Session, session_id: int) -> list[AIMessage]:
    return list(db.scalars(select(AIMessage).where(AIMessage.session_id == session_id).order_by(AIMessage.id)))


@router.get("/tools")
def available_tools(patient: Patient = Depends(security.current_patient)):
    return [{"name": t.name, "description": t.description} for t in tools.TOOLS]


@router.get("/sessions")
def sessions(q: str = Query("", max_length=80), patient: Patient = Depends(security.current_patient),
             db: Session = Depends(get_db)):
    query = select(AISession).where(AISession.patient_id == patient.id).order_by(AISession.id.desc())
    if q.strip():  # the title or anything said in the conversation
        said = select(AIMessage.session_id).where(AIMessage.content.icontains(q.strip(), autoescape=True))
        query = query.where(or_(AISession.title.icontains(q.strip(), autoescape=True), AISession.id.in_(said)))
    rows = db.scalars(query)
    return [{"id": s.id, "title": s.title, "created_at": s.created_at} for s in rows]


@router.post("/sessions", status_code=201)
def new_session(patient: Patient = Depends(security.current_patient), db: Session = Depends(get_db)):
    session = AISession(patient_id=patient.id)
    db.add(session)
    db.commit()
    return {"id": session.id, "title": session.title, "created_at": session.created_at}


@router.get("/sessions/{session_id}/messages")
def history(session_id: int, patient: Patient = Depends(security.current_patient), db: Session = Depends(get_db)):
    own(db, patient, session_id)
    return [{"id": m.id, "role": m.role, "content": m.content, "meta": m.meta} for m in messages(db, session_id)]


@router.delete("/sessions/{session_id}")
def clear(session_id: int, patient: Patient = Depends(security.current_patient), db: Session = Depends(get_db)):
    db.delete(own(db, patient, session_id))
    db.commit()
    return {"ok": True}


@router.post("/sessions/{session_id}/messages", dependencies=limited)
def chat(session_id: int, body: schemas.ChatIn, request: Request,
         patient: Patient = Depends(security.current_patient), db: Session = Depends(get_db)):
    session = own(db, patient, session_id)
    asked = [m.content for m in messages(db, session_id) if m.role == "user"]
    reply = assistant.answer(db, get_llm(), body.message, body.language, asked,
                             act=lambda question: tools.run(db, patient, question))
    if reply["kind"] == "tool":
        security.audit(db, patient.user, f"assistant.tool.{reply['tool']}", "session", session_id, request)
    if not asked:
        session.title = body.message[:120]
    db.add(AIMessage(session_id=session_id, role="user", content=body.message))
    db.add(AIMessage(session_id=session_id, role="assistant", content=reply["answer"], meta=reply))
    db.commit()
    return reply


@router.put("/sessions/{session_id}/messages/{message_id}/feedback")
def feedback(session_id: int, message_id: int, body: schemas.FeedbackIn,
             patient: Patient = Depends(security.current_patient), db: Session = Depends(get_db)):
    own(db, patient, session_id)
    message = db.get(AIMessage, message_id)
    if not message or message.session_id != session_id or message.role != "assistant":
        raise HTTPException(404, "Message not found")
    message.meta = {**message.meta, "feedback": body.rating}
    db.commit()
    return {"ok": True}


@router.post("/symptom-guidance", dependencies=limited)
def symptom_guidance(body: schemas.SymptomIn, patient: Patient = Depends(security.current_patient)):
    """Collects details for a doctor. It does not classify risk or suggest a cause."""
    emergency = safety.is_emergency(body.description)
    summary = (f"Symptoms: {body.description}\nDuration: {body.duration_days} day(s)\n"
               f"Self-rated severity: {body.severity}")
    return {
        "emergency": emergency,
        "message": safety.MESSAGES["emergency"][body.language] if emergency else
        "Please discuss these symptoms with a doctor. Get urgent care if they suddenly worsen, or if you have "
        "chest pain, trouble breathing, confusion, fainting or heavy bleeding (call 112 or 108).",
        "questions_to_prepare": ["When did it start, and has it changed?", "What makes it better or worse?",
                                 "Any fever, pain elsewhere, or other new symptoms?",
                                 "Which medicines and allergies do you have?"],
        "summary_for_doctor": summary,
        "notice": safety.MESSAGES["notice"][body.language],
    }

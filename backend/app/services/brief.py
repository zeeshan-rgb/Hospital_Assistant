"""Pre-visit summary and note drafts for a doctor.

The summary is compiled, not generated: every line is copied from a record the doctor may read.
A model may only add a short narrative and questions, only when the patient has allowed it, and its
output is rejected if it contains a number that was not in the material it was given.
"""
import re
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Appointment, Consultation, Handover, MedicalRecord
from .appointments import tz
from .consent import has_consent

NOTE_SECTIONS = "Examination:\n\nAssessment:\n\nPlan:\n"


def day(moment: datetime) -> str:
    return moment.astimezone(tz()).strftime("%d %b %Y")


def build(db: Session, appt: Appointment) -> dict:
    """Only what this doctor is allowed to see about this patient."""
    doctor_id, patient_id = appt.doctor_id, appt.patient_id
    records_shared = has_consent(db, doctor_id, patient_id, "records")
    handover_shared = has_consent(db, doctor_id, patient_id, "handover")
    consultations = list(db.scalars(select(Consultation).join(Appointment).where(
        Appointment.doctor_id == doctor_id, Appointment.patient_id == patient_id,
        Appointment.id != appt.id).order_by(Appointment.starts_at.desc()).limit(5)).unique())
    today = datetime.now(tz()).date()
    summaries = db.scalars(select(Handover).where(
        Handover.patient_id == patient_id, Handover.doctor_id == doctor_id)
        .order_by(Handover.id.desc()).limit(3)) if handover_shared else []
    records = db.scalars(select(MedicalRecord).where(MedicalRecord.patient_id == patient_id)
                         .order_by(MedicalRecord.uploaded_at.desc()).limit(3)) if records_shared else []
    return {
        "reason": appt.reason,
        "summaries": [{"text": h.summary, "date": day(h.created_at)} for h in summaries],
        "consultations": [{"date": day(c.appointment.starts_at), "notes": c.notes,
                           "follow_up_on": c.follow_up_on} for c in consultations],
        "medicines": [{"medication": p.medication, "dosage": p.dosage, "until": p.end_date}
                      for c in consultations for p in c.prescriptions if p.end_date >= today],
        "reports": [{"id": r.id, "title": r.title, "uploaded": day(r.uploaded_at),
                     "report_date": r.extracted.get("report_date", ""),
                     "tests": [{**{k: t[k] for k in ("name", "value", "unit", "reference_range", "confidence")},
                                "review": t.get("review")}
                               for t in r.extracted.get("tests", [])[:30]]} for r in records],
        "not_shared": [label for shared, label in ((records_shared, "medical reports"),
                                                   (handover_shared, "patient-written summaries")) if not shared],
    }


def _history(brief: dict) -> str:
    parts = [f"Reason for visit: {brief['reason'] or 'not given'}"]
    parts += [f"Patient wrote on {s['date']}: {s['text']}" for s in brief["summaries"]]
    parts += [f"Previous consultation on {c['date']}: {c['notes']}" for c in brief["consultations"]]
    parts += [f"Current medicine: {m['medication']}, {m['dosage']}, until {m['until']}" for m in brief["medicines"]]
    return "\n".join(parts)


def _values(brief: dict) -> str:
    lines = []
    for r in brief["reports"]:
        lines.append(f"{r['title']} ({r['report_date'] or r['uploaded']}), values as printed:")
        lines += [f"  {t['name']}: {t['value']} {t['unit']}".rstrip()
                  + (f" [range {t['reference_range']}]" if t["reference_range"] else "")
                  + (" (check against original)" if t["confidence"] == "low" else "")
                  + (f" (patient says the report reads {t['review']['value']})"
                     if (t.get("review") or {}).get("status") == "corrected" else "") for t in r["tests"]]
    return "\n".join(lines)


def template_notes(brief: dict) -> str:
    return "\n\n".join(filter(None, [_history(brief), _values(brief), NOTE_SECTIONS]))


def material(brief: dict, patient_name: str) -> str:
    """What is sent to the model: no name, email or phone number."""
    text = "\n".join(filter(None, [_history(brief), _values(brief)]))
    for part in [patient_name, *[p for p in patient_name.split() if len(p) > 2]]:
        text = re.sub(re.escape(part), "[patient]", text, flags=re.IGNORECASE)
    text = re.sub(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", "[email]", text)
    return re.sub(r"\+?\d[\d -]{8,}\d", "[phone]", text)


def numbers(text: str) -> set[str]:
    return set(re.findall(r"\d+(?:\.\d+)?", text))


def ai_notes(brief: dict, source: str, drafted: dict) -> str | None:
    """None when the model's text cannot be trusted."""
    summary = str(drafted.get("summary", "")).strip()
    questions = [str(q).strip() for q in drafted.get("questions", []) if str(q).strip()][:6]
    if not summary or numbers(" ".join([summary, *questions])) - numbers(source):
        return None
    asked = "\n".join(f"- {q}" for q in questions)
    return "\n\n".join(filter(None, [
        f"AI-written summary (verify before use):\n{summary}",
        f"Questions you might ask:\n{asked}" if asked else "",
        f"Reason for visit: {brief['reason'] or 'not given'}", _values(brief), NOTE_SECTIONS]))

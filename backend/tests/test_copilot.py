from datetime import datetime, timedelta, timezone

from sqlalchemy import update

from app.api import doctor as doctor_api
from app.models import Appointment

from .conftest import book, free_slot, register

SUMMARY = "Headache for 3 days. I am Demo Patient, call 9876543210."


class FakeLLM:
    def __init__(self, reply):
        self.reply, self.sent = reply, []

    def draft(self, material):
        self.sent.append(material)
        return self.reply


def setup_visit(patient, doctor_id, ai=False):
    appt = book(patient, doctor_id, free_slot(patient, doctor_id)).json()["id"]
    patient.post("/api/handovers", json={"doctor_id": doctor_id, "summary": SUMMARY})
    if ai:
        assert patient.post("/api/consents", json={"doctor_id": doctor_id, "purpose": "ai"}).status_code == 201
    return appt, f"/api/doctor/appointments/{appt}"


def test_summary_holds_only_what_was_shared(patient, doctor, other_doctor, doctor_id):
    appt, url = setup_visit(patient, doctor_id)
    brief = doctor.get(f"{url}/workspace").json()["brief"]
    assert brief["summaries"][0]["text"] == SUMMARY
    assert brief["reports"] == [] and brief["not_shared"] == ["medical reports"]
    assert other_doctor.get(f"{url}/workspace").status_code == 404
    assert patient.get(f"{url}/workspace").status_code == 403
    draft = doctor.post(f"{url}/draft", json={}).json()
    assert draft["origin"] == "template" and "Headache for 3 days" in draft["notes"]
    assert "Assessment:\n\nPlan:" in draft["notes"]


def test_ai_needs_the_patients_permission(patient, doctor, doctor_id, monkeypatch):
    llm = FakeLLM({"summary": "x", "questions": []})
    monkeypatch.setattr(doctor_api, "get_llm", lambda: llm)
    _, url = setup_visit(patient, doctor_id)
    assert doctor.post(f"{url}/draft", json={"use_ai": True}).status_code == 409
    assert llm.sent == []


def test_ai_draft_is_deidentified_and_must_be_reviewed(patient, doctor, doctor_id, monkeypatch, db):
    llm = FakeLLM({"summary": "Reports headache for 3 days.", "questions": ["When is it worst?"]})
    monkeypatch.setattr(doctor_api, "get_llm", lambda: llm)
    appt, url = setup_visit(patient, doctor_id, ai=True)
    draft = doctor.post(f"{url}/draft", json={"use_ai": True}).json()
    assert draft["origin"] == "ai" and draft["status"] == "draft"
    (sent,) = llm.sent
    assert "Demo" not in sent and "9876543210" not in sent and "Headache" in sent
    # editing does not remove the AI origin, and an unreviewed note cannot be signed
    doctor.put(f"{url}/draft", json={"notes": "Edited"})
    soon = datetime.now(timezone.utc) + timedelta(minutes=1)
    db.execute(update(Appointment).where(Appointment.id == appt).values(
        starts_at=soon, ends_at=soon + timedelta(minutes=20)))
    db.commit()
    assert doctor.post(f"{url}/consultation", json={"notes": "Edited"}).status_code == 409
    signed = doctor.post(f"{url}/consultation", json={"notes": "Edited", "reviewed": True})
    assert signed.status_code == 201
    assert doctor.get(f"{url}/workspace").json()["draft"]["status"] == "approved"


def test_invented_numbers_are_rejected(patient, doctor, doctor_id, monkeypatch):
    monkeypatch.setattr(doctor_api, "get_llm", lambda: FakeLLM({"summary": "Temperature 39.5.", "questions": []}))
    _, url = setup_visit(patient, doctor_id, ai=True)
    draft = doctor.post(f"{url}/draft", json={"use_ai": True}).json()
    assert draft["origin"] == "template" and draft["warning"] and "39.5" not in draft["notes"]


def test_withdrawing_permission_discards_unsigned_drafts(patient, doctor, doctor_id):
    _, url = setup_visit(patient, doctor_id)
    doctor.post(f"{url}/draft", json={})
    consent = next(c for c in patient.get("/api/consents").json() if c["purpose"] == "handover")
    patient.post(f"/api/consents/{consent['id']}/revoke")
    space = doctor.get(f"{url}/workspace").json()
    assert space["draft"] is None and space["brief"]["summaries"] == []


def test_queue_and_patient_list(patient, doctor, doctor_id):
    book(patient, doctor_id, free_slot(patient, doctor_id))
    queue = doctor.get("/api/doctor/queue").json()
    assert len(queue["next"]) == 1 and queue["awaiting_note"] == []
    (row,) = doctor.get("/api/doctor/patients").json()
    assert row["next_visit"] and row["last_visit"] is None
    assert register("queue.other@demo.example.com").get("/api/doctor/queue").status_code == 403

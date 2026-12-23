import pytest

from app.ai import safety, tools

from .conftest import book, free_slot, register
from .test_assistant import EDUCATION_ONLY, ask
from .test_records import upload


@pytest.mark.parametrize("question", EDUCATION_ONLY)
def test_education_questions_do_not_trigger_tools(db, question):
    assert tools.run(db, None, question) is None


def test_appointment_questions_are_not_mistaken_for_diagnosis():
    assert not safety.is_restricted("Do I have any upcoming appointments?")
    assert safety.is_restricted("Do I have diabetes?")


def test_booking_is_only_proposed_until_confirmed(patient, doctor_id):
    reply = ask(patient, "I want to book an appointment")
    assert reply["kind"] == "tool" and reply["tool"] == "book" and reply["proposals"]
    assert patient.get("/api/appointments").json() == []  # asking booked nothing
    proposal = reply["proposals"][0]
    assert book(patient, proposal["doctor_id"], proposal["slots"][0]).status_code == 201
    listed = ask(patient, "Do I have any appointments?")
    assert listed["tool"] == "appointments" and len(listed["items"]) == 1


def test_a_named_speciality_narrows_the_doctors(patient, other_doctor):
    departments = {d["name"] for d in patient.get("/api/departments").json()}
    assert "Cardiology" in departments
    offered = ask(patient, "book an appointment with a cardiologist")["proposals"]
    assert offered and {p["department"] for p in offered} == {"Cardiology"}


def test_tools_show_only_the_patients_own_data(patient, doctor_id):
    upload(patient)
    book(patient, doctor_id, free_slot(patient, doctor_id))
    assert len(ask(patient, "show my reports")["items"]) == 1
    stranger = register("concierge.other@demo.example.com")
    for question in ("show my reports", "show my appointments", "show my medicines"):
        assert ask(stranger, question)["items"] == []


def test_safety_rules_run_before_tools(patient):
    assert ask(patient, "I have chest pain, book an appointment")["kind"] == "emergency"
    assert ask(patient, "which medicine should I take? book an appointment")["kind"] == "restricted"


def test_history_search_and_feedback(patient):
    session = patient.post("/api/assistant/sessions").json()["id"]
    url = f"/api/assistant/sessions/{session}"
    patient.post(url + "/messages", json={"message": "What is TSH?"})
    assert [s["id"] for s in patient.get("/api/assistant/sessions?q=thyroid").json()] == [session]
    assert patient.get("/api/assistant/sessions?q=%25%25").json() == []
    said = patient.get(url + "/messages").json()
    target = f"{url}/messages/{said[1]['id']}/feedback"
    assert patient.put(target, json={"rating": "up"}).status_code == 200
    assert patient.get(url + "/messages").json()[1]["meta"]["feedback"] == "up"
    assert register("concierge.third@demo.example.com").put(target, json={"rating": "down"}).status_code == 404
    assert patient.put(f"{url}/messages/{said[0]['id']}/feedback", json={"rating": "up"}).status_code == 404


@pytest.mark.parametrize("question,tool", [
    ("मेरी अपॉइंटमेंट दिखाएँ", "appointments"), ("मेरी रिपोर्ट दिखाएँ", "reports"), ("मेरी दवाइयाँ दिखाएँ", "medicines"),
    ("कार्डियोलॉजिस्ट के साथ अपॉइंटमेंट बुक करें", "book"), ("నా అపాయింట్‌మెంట్లు చూపించు", "appointments"),
    ("నా రిపోర్టులు చూపించు", "reports"), ("నా మందులు చూపించు", "medicines"),
    ("కార్డియాలజిస్ట్‌తో అపాయింట్‌మెంట్ బుక్ చేయండి", "book"),
])
def test_the_translated_examples_work_without_a_model(patient, question, tool):
    assert ask(patient, question, "hi" if question.startswith(("म", "क")) else "te").get("tool") == tool

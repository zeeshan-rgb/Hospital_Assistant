"""A patient's arrival: check-in, the queue, nursing intake and the doctor."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import pytest
from sqlalchemy import select

from app.config import get_settings
from app.models import Appointment, Doctor, Patient, User, VisitEvent
from app.services import visits
from app.services.appointments import tz

from .conftest import register, signed_in


@pytest.fixture
def desk():
    return signed_in("reception@demo.example.com")


@pytest.fixture
def nurse():
    return signed_in("nurse@demo.example.com")


def today_at(db, hour, patient_email="patient@demo.example.com", day=0):
    """An appointment today with Dr. Asha, put in directly because today's slots may already be past."""
    start = datetime.now(tz()).replace(hour=hour, minute=0, second=0, microsecond=0) + timedelta(days=day)
    a = Appointment(patient_id=db.scalar(select(Patient.id).join(Patient.user).where(User.email == patient_email)),
                    doctor_id=db.scalar(select(Doctor.id).join(Doctor.user).where(User.email == "asha@demo.example.com")),
                    starts_at=start, ends_at=start + timedelta(minutes=20), reason="Headache since Monday")
    db.add(a)
    db.commit()
    return a.id


def test_arrival_through_to_consultation(db, patient, desk, nurse, doctor, other_doctor):
    appointment = today_at(db, 23)  # late in the day, so calling the patient in is what permits the consultation
    (mine,) = patient.get("/api/visits/today").json()
    assert mine["token"] is None and mine["code"]

    arrival = desk.post("/api/reception/check-ins", json={"code": mine["code"].upper()})
    assert arrival.status_code == 201, arrival.text
    visit, token = arrival.json()["visit_id"], arrival.json()["token"]
    assert token == "GM-001" and arrival.json()["stage"] == "checked_in"
    assert desk.post("/api/reception/check-ins", json={"appointment_id": appointment}).status_code == 409
    assert patient.get("/api/visits/today").json()[0]["token"] == token
    assert patient.post(f"/api/appointments/{appointment}/cancel").status_code == 409

    url = f"/api/nursing/visits/{visit}"
    assert nurse.post(url + "/observations", json={"pulse": 72}).status_code == 409  # intake not started
    assert doctor.post(f"/api/doctor/visits/{visit}/call").status_code == 409  # not in the waiting room yet
    assert nurse.post(url + "/start").status_code == 200
    first = nurse.post(url + "/observations", json={"pulse": 172, "systolic": 118, "diastolic": 76}).json()
    fixed = nurse.post(url + "/observations", json={"pulse": 72, "replaces_id": first[0]["id"]}).json()
    assert [(o["pulse"], o["replaced"], o["author"]) for o in fixed] == [(72, False, "Demo Nurse"),
                                                                        (172, True, "Demo Nurse")]
    assert nurse.post(url + "/observations", json={"replaces_id": first[0]["id"], "pulse": 70}).status_code == 409
    assert nurse.post(url + "/observations", json={"note": "  "}).status_code == 422
    assert nurse.post(url + "/observations", json={"pulse": 900}).status_code == 422
    assert nurse.post(url + "/ready").status_code == 200

    assert desk.get("/api/queue/board").json() == [{"department": "General Medicine", "now": [], "waiting": [token]}]
    assert other_doctor.get("/api/doctor/visits").json() == []
    assert other_doctor.post(f"/api/doctor/visits/{visit}/call").status_code == 404
    assert [v["token"] for v in doctor.get("/api/doctor/visits").json()] == [token]
    assert doctor.post(f"/api/doctor/visits/{visit}/call").status_code == 200
    assert desk.get("/api/queue/board").json()[0]["now"] == [token]
    workspace = doctor.get(f"/api/doctor/appointments/{appointment}/workspace").json()
    assert workspace["observations"][0]["pulse"] == 72

    saved = doctor.post(f"/api/doctor/appointments/{appointment}/consultation",
                        json={"notes": "Seen.", "patient_summary": "Rest.", "prescriptions": [], "reviewed": True})
    assert saved.status_code == 201, saved.text
    assert desk.get("/api/queue/board").json() == []
    assert nurse.get(url).status_code == 404  # the visit is closed, so the nurse's access ends
    stages = db.scalars(select(VisitEvent.to_stage).order_by(VisitEvent.id)).all()
    assert stages == ["checked_in", "intake", "waiting", "consultation", "done"]
    assert patient.get("/api/export").json()["visits"][0]["observations"][0]["pulse"] == 72
    assert any(token in n["message"] for n in patient.get("/api/notifications").json())


def test_only_listed_moves_are_allowed(db, desk):
    assert desk.post("/api/reception/check-ins", json={"appointment_id": today_at(db, 10)}).status_code == 201
    visit = visits.today(db)[0]
    nurse_user = db.scalar(select(User).where(User.role == "nurse"))
    for stage in ("consultation", "done", "checked_in"):
        with pytest.raises(Exception, match="cannot move"):
            visits.move(db, visit, stage, nurse_user)
    with pytest.raises(Exception, match="permission"):
        visits.move(db, visit, "left", nurse_user)


def test_two_desks_never_hand_out_the_same_token(db):
    emails = [f"p{i}@demo.example.com" for i in range(6)]
    for email in emails:
        register(email)
    appointments = [today_at(db, 9 + i, email) for i, email in enumerate(emails)]
    clients = [signed_in("reception@demo.example.com") for _ in appointments]
    with ThreadPoolExecutor(6) as pool:
        replies = list(pool.map(lambda pair: pair[0].post("/api/reception/check-ins", json={"appointment_id": pair[1]}),
                                zip(clients, appointments, strict=True)))
    assert [r.status_code for r in replies] == [201] * 6
    assert sorted(r.json()["token"] for r in replies) == [f"GM-00{i}" for i in range(1, 7)]


def test_check_in_is_for_today_and_needs_a_true_code(db, desk, patient):
    tomorrow = today_at(db, 9, day=1)
    assert desk.post("/api/reception/check-ins", json={"appointment_id": tomorrow}).status_code == 409
    appointment = db.get(Appointment, tomorrow)
    real = visits.check_in_code(appointment)
    for code in (f"{tomorrow}-00000000", "99999-" + real.split("-")[1], "nonsense", "١-" + real.split("-")[1]):
        assert desk.post("/api/reception/check-ins", json={"code": code}).status_code == 404, code
    assert desk.post("/api/reception/check-ins", json={}).status_code == 422
    assert patient.post("/api/reception/check-ins", json={"code": real}).status_code == 403


def test_registration_warns_about_a_likely_duplicate(desk):
    body = {"full_name": "Ravi Kumar", "phone": "+91 98765 43210", "date_of_birth": "1980-05-01"}
    first = desk.post("/api/reception/patients", json=body)
    assert first.status_code == 201 and first.json()["patient"]["number"].startswith("MN-")
    same_phone = desk.post("/api/reception/patients", json={"full_name": "R Kumar", "phone": "9876543210"})
    assert same_phone.status_code == 200 and same_phone.json()["matches"][0]["name"] == "Ravi Kumar"
    same_person = desk.post("/api/reception/patients", json={**body, "phone": "9000000000", "full_name": "ravi kumar"})
    assert same_person.json()["created"] is False
    anyway = desk.post("/api/reception/patients", json={**body, "confirm_new": True})
    assert anyway.status_code == 201
    number = first.json()["patient"]["number"]
    assert [p["number"] for p in desk.get("/api/reception/patients", params={"q": number}).json()] == [number]
    assert len(desk.get("/api/reception/patients", params={"q": "kumar"}).json()) == 2


def test_walk_in_takes_a_free_time_and_can_be_seen_at_once(db, desk, nurse, doctor, doctor_id):
    person = desk.post("/api/reception/patients", json={"full_name": "Walk Person", "phone": "9111111111"}).json()
    body = {"patient_id": person["patient"]["id"], "doctor_id": doctor_id}
    arrival = desk.post("/api/reception/walk-ins", json=body)
    if datetime.now(tz()).hour >= 23 and arrival.status_code == 409:
        pytest.skip("too close to midnight for another time today")
    assert arrival.status_code == 201, arrival.text
    visit = arrival.json()["visit_id"]
    assert nurse.post(f"/api/nursing/visits/{visit}/start").status_code == 200
    assert nurse.post(f"/api/nursing/visits/{visit}/ready").status_code == 200
    assert doctor.post(f"/api/doctor/visits/{visit}/call").status_code == 200
    assert doctor.post(f"/api/doctor/visits/{visit}/return").status_code == 200
    again = desk.post(f"/api/reception/visits/{visit}/leave")
    assert again.status_code == 200
    assert desk.get("/api/reception/today").json()[0]["status"] == "cancelled"


def test_without_nursing_a_patient_goes_straight_to_the_waiting_room(db, desk, monkeypatch):
    monkeypatch.setattr(get_settings(), "features", "reception")
    reply = desk.post("/api/reception/check-ins", json={"appointment_id": today_at(db, 11)})
    assert reply.json()["stage"] == "waiting"

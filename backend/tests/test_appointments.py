from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Appointment

from .conftest import book, free_slot, register


def test_booking_removes_the_slot_and_notifies(patient, doctor, doctor_id):
    start = free_slot(patient, doctor_id)
    assert book(patient, doctor_id, start).status_code == 201
    day = start[:10]
    remaining = patient.get(f"/api/doctors/{doctor_id}/slots", params={"day": day}).json()
    assert start not in [s["starts_at"] for s in remaining]
    assert any("booked" in n["message"] for n in doctor.get("/api/notifications").json())


def test_same_slot_cannot_be_booked_twice(patient, doctor_id):
    start = free_slot(patient, doctor_id)
    assert book(patient, doctor_id, start).status_code == 201
    assert book(register("b@demo.example.com"), doctor_id, start).status_code == 409


def test_concurrent_requests_book_once(patient, doctor_id):
    start = free_slot(patient, doctor_id)
    clients = [patient] + [register(f"race{i}@demo.example.com") for i in range(4)]
    with ThreadPoolExecutor(5) as pool:
        codes = list(pool.map(lambda c: book(c, doctor_id, start).status_code, clients))
    assert sorted(codes) == [201, 409, 409, 409, 409]


def test_database_rejects_overlap_even_without_app_checks(db, patient, doctor_id):
    appt = book(patient, doctor_id, free_slot(patient, doctor_id)).json()
    start = datetime.fromisoformat(appt["starts_at"]) + timedelta(minutes=5)
    db.add(Appointment(patient_id=appt["patient_id"], doctor_id=doctor_id, starts_at=start,
                       ends_at=start + timedelta(minutes=20)))
    with pytest.raises(IntegrityError):
        db.commit()


def test_patient_cannot_be_in_two_places(patient, other_doctor, doctor_id):
    start = free_slot(patient, doctor_id)
    assert book(patient, doctor_id, start).status_code == 201
    second = other_doctor.get("/api/doctor/profile").json()["id"]
    r = book(patient, second, start)
    assert r.status_code == 409 and "already have" in r.json()["detail"]


def test_cancel_frees_the_slot(patient, doctor_id):
    start = free_slot(patient, doctor_id)
    appt = book(patient, doctor_id, start).json()
    assert patient.post(f"/api/appointments/{appt['id']}/cancel").json()["status"] == "cancelled"
    assert patient.post(f"/api/appointments/{appt['id']}/cancel").status_code == 409
    assert book(patient, doctor_id, start).status_code == 201


def test_reschedule(patient, doctor_id):
    appt = book(patient, doctor_id, free_slot(patient, doctor_id)).json()
    new = free_slot(patient, doctor_id, index=3)
    r = patient.post(f"/api/appointments/{appt['id']}/reschedule", json={"starts_at": new, "confirm": True})
    assert r.status_code == 200, r.text
    assert datetime.fromisoformat(r.json()["starts_at"]) == datetime.fromisoformat(new)


def test_invalid_times_and_missing_confirmation(patient, doctor_id):
    past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    assert book(patient, doctor_id, past).status_code == 409
    off_grid = datetime.fromisoformat(free_slot(patient, doctor_id)) + timedelta(minutes=7)
    assert book(patient, doctor_id, off_grid.isoformat()).status_code == 409
    r = patient.post("/api/appointments", json={"doctor_id": doctor_id, "starts_at": off_grid.isoformat()})
    assert r.status_code == 422


def test_availability_windows_must_not_overlap(doctor):
    windows = [{"weekday": 0, "start_time": "09:00", "end_time": "12:00"},
               {"weekday": 0, "start_time": "11:00", "end_time": "13:00"}]
    assert doctor.put("/api/doctor/availability", json=windows).status_code == 422


def test_consultation_creates_prescription_reminders(db, patient, doctor, doctor_id):
    appt = book(patient, doctor_id, free_slot(patient, doctor_id)).json()
    body = {"notes": "private note", "patient_summary": "Rest well",
            "prescriptions": [{"medication": "Demo Tablet", "dosage": "1 tablet", "start_date": "2020-01-01",
                               "end_date": "2099-01-01", "times": ["08:00", "20:00"]}]}
    url = f"/api/doctor/appointments/{appt['id']}/consultation"
    assert doctor.post(url, json=body).status_code == 409  # still in the future
    row = db.get(Appointment, appt["id"])
    row.starts_at = datetime.now(timezone.utc) - timedelta(minutes=5)
    row.ends_at = datetime.now(timezone.utc) + timedelta(minutes=15)
    db.commit()
    assert doctor.post(url, json=body).status_code == 201
    assert [r["time"] for r in patient.get("/api/reminders").json()] == ["08:00:00", "20:00:00"]
    seen = patient.get("/api/consultations").json()[0]
    assert seen["patient_summary"] == "Rest well" and "notes" not in seen

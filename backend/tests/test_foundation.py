"""Regressions for the defects listed in docs/PROJECT_AUDIT.md."""
from datetime import date, datetime, timedelta, timezone

import pymupdf
from sqlalchemy import update

from app.models import Appointment, User
from app.services.reports import extract

from .conftest import book, client, free_slot, signed_in


def test_deactivated_doctor_shows_no_slots(patient, doctor_id, db):
    slot = free_slot(patient, doctor_id)
    day = slot[:10]
    db.execute(update(User).where(User.email == "asha@demo.example.com").values(is_active=False))
    db.commit()
    assert patient.get(f"/api/doctors/{doctor_id}/slots", params={"day": day}).json() == []


def test_second_consultation_for_an_appointment_is_refused(patient, doctor, doctor_id, db):
    appt = book(patient, doctor_id, free_slot(patient, doctor_id)).json()["id"]
    soon = datetime.now(timezone.utc) + timedelta(minutes=1)
    db.execute(update(Appointment).where(Appointment.id == appt).values(
        starts_at=soon, ends_at=soon + timedelta(minutes=20)))
    db.commit()
    url = f"/api/doctor/appointments/{appt}/consultation"
    assert doctor.post(url, json={"notes": "First"}).status_code == 201
    # A concurrent request passes the status check; reproduce that by reopening the appointment.
    db.execute(update(Appointment).where(Appointment.id == appt).values(status="booked"))
    db.commit()
    second = doctor.post(url, json={"notes": "Second"})
    assert second.status_code == 409, second.text


def test_implausible_birth_dates_are_refused(patient):
    for bad in (date.today() + timedelta(days=30), date(1850, 1, 1)):
        r = patient.put("/api/profile", json={"full_name": "Demo Patient", "date_of_birth": bad.isoformat()})
        assert r.status_code == 422, bad


def test_successful_sign_ins_are_not_limited_and_failures_lock_one_account_only():
    for _ in range(15):
        signed_in("patient@demo.example.com")
    c = client()
    wrong = {"email": "asha@demo.example.com", "password": "not-the-password"}
    codes = [c.post("/api/auth/login", json=wrong).status_code for _ in range(11)]
    assert codes == [401] * 10 + [429]
    signed_in("imran@demo.example.com")


def test_lists_are_paged_and_report_the_total(patient, admin, doctor_id):
    for index in range(3):
        assert book(patient, doctor_id, free_slot(patient, doctor_id, index)).status_code == 201
    first = patient.get("/api/appointments", params={"limit": 2})
    rest = patient.get("/api/appointments", params={"limit": 2, "offset": 2})
    assert first.headers["x-total-count"] == "3"
    assert len(first.json()) == 2 and len(rest.json()) == 1
    assert {a["id"] for a in first.json()}.isdisjoint(a["id"] for a in rest.json())

    everyone = admin.get("/api/admin/users", params={"limit": 1})
    assert len(everyone.json()) == 1 and int(everyone.headers["x-total-count"]) >= 4
    found = admin.get("/api/admin/users", params={"q": "ASHA@"})
    assert [u["email"] for u in found.json()] == ["asha@demo.example.com"]
    assert found.headers["x-total-count"] == "1"
    assert admin.get("/api/admin/users", params={"q": "%"}).json() == []  # wildcards are literal
    log = admin.get("/api/admin/audit", params={"limit": 2})
    assert len(log.json()) == 2 and int(log.headers["x-total-count"]) > 2


def test_extracted_rows_carry_their_position_even_on_rotated_pages():
    for rotation in (0, 90):
        doc = pymupdf.open()
        page = doc.new_page(width=600, height=800)
        page.insert_text((60, 200), "Haemoglobin 13.4 g/dL 13.0 - 17.0")
        page.set_rotation(rotation)
        _, extracted = extract(doc)
        x0, y0, x1, y1 = extracted["tests"][0]["box"]
        assert 0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1
        # Text near the top of the upright page sits on the right once turned a quarter.
        assert (y1 < 0.3) if rotation == 0 else (x0 > 0.7)

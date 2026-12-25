"""Beds, bills and what a caregiver may see."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.models import Admission, Appointment, Bed, CareGrant, Doctor, Patient, User
from app.services.appointments import tz

from .conftest import register, signed_in


@pytest.fixture
def billing_desk():
    return signed_in("billing@demo.example.com")


@pytest.fixture
def carer():
    return signed_in("caregiver@demo.example.com")


@pytest.fixture
def nurse():
    return signed_in("nurse@demo.example.com")


def visit_for(db, email="patient@demo.example.com", hours_ago=1):
    start = datetime.now(tz()).replace(second=0, microsecond=0) - timedelta(hours=hours_ago)
    a = Appointment(patient_id=db.scalar(select(Patient.id).join(Patient.user).where(User.email == email)),
                    doctor_id=db.scalar(select(Doctor.id).join(Doctor.user).where(User.email == "asha@demo.example.com")),
                    starts_at=start, ends_at=start + timedelta(minutes=20), reason="Chest cold")
    db.add(a)
    db.commit()
    return a.id


def bed(db, label):
    return db.scalar(select(Bed.id).where(Bed.label == label))


def consult(doctor, visit):
    reply = doctor.post(f"/api/doctor/appointments/{visit}/consultation",
                        json={"notes": "Private note.", "patient_summary": "Rest.", "prescriptions": []})
    assert reply.status_code == 201, reply.text


def test_admit_transfer_and_discharge(db, doctor, other_doctor, nurse):
    visit = visit_for(db)
    base = f"/api/doctor/appointments/{visit}"
    assert other_doctor.post(f"{base}/admission", json={"bed_id": bed(db, "G-1")}).status_code == 404
    assert doctor.post(f"{base}/admission", json={"bed_id": bed(db, "G-1")}).status_code == 201
    row = db.scalars(select(Admission)).unique().one()
    assert doctor.post(f"/api/doctor/admissions/{row.id}/discharge").status_code == 409  # no summary yet
    moved = nurse.post(f"/api/nursing/admissions/{row.id}/transfer", json={"bed_id": bed(db, "C-1")})
    assert moved.status_code == 200
    assert [b["bed"] for b in nurse.get("/api/nursing/wards").json() if b["patient"]] == ["C-1"]
    consult(doctor, visit)
    assert doctor.post(f"{base}/discharge", json={"summary": "Fit to go home"}).status_code == 201
    assert other_doctor.post(f"/api/doctor/admissions/{row.id}/discharge").status_code == 404
    assert doctor.post(f"/api/doctor/admissions/{row.id}/discharge").status_code == 200
    assert doctor.post(f"/api/doctor/admissions/{row.id}/discharge").status_code == 409
    assert not any(b["patient"] for b in nurse.get("/api/nursing/wards").json())


def test_one_bed_cannot_hold_two_patients(db, doctor):
    emails = [f"w{i}@demo.example.com" for i in range(4)]
    for email in emails:
        register(email)
    visits = [visit_for(db, email, i + 1) for i, email in enumerate(emails)]
    clients = [signed_in("asha@demo.example.com") for _ in visits]
    target = bed(db, "G-2")
    with ThreadPoolExecutor(4) as pool:
        codes = sorted(pool.map(
            lambda pair: pair[0].post(f"/api/doctor/appointments/{pair[1]}/admission",
                                      json={"bed_id": target}).status_code, zip(clients, visits, strict=True)))
    assert codes == [201, 409, 409, 409]


def test_the_server_totals_the_bill_and_flags_repeats(db, doctor, patient, billing_desk):
    visit = visit_for(db)
    consult(doctor, visit)
    built = billing_desk.post(f"/api/billing/visits/{visit}/invoice").json()
    assert built["total"] == 500 and built["lines"][0]["duplicate"] is False
    assert billing_desk.post(f"/api/billing/visits/{visit}/invoice").json()["total"] == 500  # not added twice
    url = f"/api/billing/invoices/{built['id']}"
    more = billing_desk.post(url + "/lines", json={"code": "consultation", "quantity": 1, "unit_price": 0}).json()
    assert more["total"] == 1000 and all(line["duplicate"] for line in more["lines"])
    assert billing_desk.post(url + "/lines", json={"code": "gold", "quantity": 1}).status_code == 422
    assert billing_desk.post(url + "/lines", json={"code": "dressing", "quantity": -1}).status_code == 422
    assert billing_desk.delete(f"{url}/lines/{more['lines'][0]['id']}").status_code == 409  # from the record
    assert billing_desk.delete(f"{url}/lines/{more['lines'][1]['id']}").json()["total"] == 500
    assert "Private note" not in billing_desk.get("/api/billing/visits").text
    assert patient.get("/api/bills").json() == []  # a draft is not shown
    assert billing_desk.post(url + "/paid").status_code == 409
    issued = billing_desk.post(url + "/issue").json()
    assert {c["item"]: c["done"] for c in issued["checklist"]}["Bill issued"] is True
    assert billing_desk.post(url + "/lines", json={"code": "dressing", "quantity": 1}).status_code == 409
    assert billing_desk.post(url + "/paid").json()["status"] == "paid"
    assert patient.get("/api/bills").json()[0]["total"] == 500


def test_a_caregiver_sees_only_what_is_shared_and_only_while_it_lasts(db, doctor, patient, carer):
    visit = visit_for(db)
    consult(doctor, visit)
    mine = db.get(Appointment, visit).patient_id
    url = f"/api/family/{mine}"
    assert carer.get(url).status_code == 404
    body = {"email": "caregiver@demo.example.com", "scopes": ["appointments"], "days": 7}
    assert patient.post("/api/caregivers", json={**body, "email": "asha@demo.example.com"}).status_code == 404
    assert patient.post("/api/caregivers", json=body).status_code == 201
    seen = carer.get(url)
    assert seen.status_code == 200 and "appointments" in seen.json() and "care" not in seen.json()
    assert "Chest cold" not in seen.text and "Private note" not in seen.text
    assert [p["patient_id"] for p in carer.get("/api/family").json()] == [mine]

    row = db.scalars(select(CareGrant)).one()
    row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db.commit()
    assert carer.get(url).status_code == 404 and carer.get("/api/family").json() == []

    new = patient.post("/api/caregivers", json={**body, "scopes": ["care", "bills"]}).json()["id"]
    assert set(carer.get(url).json()) == {"name", "scopes", "care", "bills"}
    assert patient.post(f"/api/caregivers/{new}/revoke").status_code == 200
    assert carer.get(url).status_code == 404

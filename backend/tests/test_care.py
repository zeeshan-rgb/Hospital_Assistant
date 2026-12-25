"""Doctor orders, the laboratory and the pharmacy."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import pytest
from sqlalchemy import select

from app.config import get_settings
from app.models import Appointment, Batch, Doctor, Medicine, Patient, User
from app.services.appointments import tz

from .conftest import signed_in


@pytest.fixture
def lab():
    return signed_in("lab@demo.example.com")


@pytest.fixture
def pharmacy():
    return signed_in("pharmacy@demo.example.com")


@pytest.fixture
def visit(db):
    start = datetime.now(tz()).replace(second=0, microsecond=0) - timedelta(hours=1)
    a = Appointment(patient_id=db.scalar(select(Patient.id).join(Patient.user).where(User.email == "patient@demo.example.com")),
                    doctor_id=db.scalar(select(Doctor.id).join(Doctor.user).where(User.email == "asha@demo.example.com")),
                    starts_at=start, ends_at=start + timedelta(minutes=20), reason="Tired")
    db.add(a)
    db.commit()
    return a.id


def consult(doctor, visit, medication="Paracetamol 500 mg"):
    today = datetime.now(tz()).date().isoformat()
    reply = doctor.post(f"/api/doctor/appointments/{visit}/consultation", json={
        "notes": "Seen.", "patient_summary": "Rest.",
        "prescriptions": [{"medication": medication, "dosage": "as written", "start_date": today, "end_date": today}]})
    assert reply.status_code == 201, reply.text


def test_only_the_treating_doctor_may_order(visit, doctor, other_doctor, db):
    base = f"/api/doctor/appointments/{visit}"
    for path, body in [("orders", {"test_code": "cbc"}), ("referrals", {"department_id": 1, "reason": "Review"}),
                       ("discharge", {"summary": "Fit to go home"})]:
        assert other_doctor.post(f"{base}/{path}", json=body).status_code == 404, path
    assert doctor.post(f"{base}/discharge", json={"summary": "Fit to go home"}).status_code == 409  # not seen yet
    db.scalar(select(Doctor).join(Doctor.user).where(User.email == "asha@demo.example.com")).is_approved = False
    db.commit()
    assert doctor.post(f"{base}/orders", json={"test_code": "cbc"}).status_code == 403


def test_a_patient_sees_only_verified_results(visit, doctor, patient, lab):
    base = f"/api/doctor/appointments/{visit}"
    order = doctor.post(f"{base}/orders", json={"test_code": "glucose"}).json()["id"]
    assert doctor.post(f"{base}/orders", json={"test_code": "glucose"}).status_code == 409
    assert doctor.post(f"{base}/orders", json={"test_code": "nope"}).status_code == 422
    url = f"/api/lab/orders/{order}"
    values = {"values": {"Fasting glucose": "held-back"}}
    assert lab.post(url + "/results", json=values).status_code == 409  # no sample yet
    assert lab.post(url + "/verify").status_code == 409
    assert lab.post(url + "/collect").json()["sample_code"].startswith("S-")
    assert lab.post(url + "/collect").status_code == 409
    assert doctor.post(f"/api/doctor/orders/{order}/cancel").status_code == 409
    assert lab.post(url + "/results", json={"values": {"Sodium": "1"}}).status_code == 422
    assert lab.post(url + "/results", json=values).status_code == 200
    for seen in (patient.get("/api/care").json()["orders"][0],
                 doctor.get(f"{base}/workspace").json()["orders"][0],
                 patient.get("/api/export").json()["care"]["orders"][0]):
        assert seen["status"] == "entered" and seen["results"] == [] and "held-back" not in str(seen)
    assert lab.post(url + "/return").status_code == 200
    assert lab.post(url + "/results", json={"values": {"Fasting glucose": "99"}}).status_code == 200
    assert lab.post(url + "/verify").status_code == 200
    assert lab.post(url + "/results", json=values).status_code == 409  # a verified result is final
    (seen,) = patient.get("/api/care").json()["orders"]
    assert seen["results"] == [{"name": "Fasting glucose", "value": "99", "unit": "mg/dL", "range": "70 - 100"}]
    assert "notes" not in str(lab.get("/api/lab/orders").json()[0].keys())


def test_referral_and_discharge_reach_the_patient(visit, doctor, patient):
    consult(doctor, visit)
    base = f"/api/doctor/appointments/{visit}"
    assert doctor.post(f"{base}/referrals", json={"department_id": 2, "reason": "Heart review"}).status_code == 201
    assert doctor.post(f"{base}/discharge", json={"summary": "Fit to go home"}).status_code == 201
    assert doctor.post(f"{base}/discharge", json={"summary": "Again"}).status_code == 409
    mine = patient.get("/api/care").json()
    assert mine["referrals"][0]["department"] == "Cardiology"
    assert mine["discharges"][0]["summary"] == "Fit to go home"


def batch(db, batch_no):
    db.expire_all()
    return db.scalars(select(Batch).where(Batch.batch_no == batch_no)).unique().one()


def test_dispensing_needs_a_prescription_and_good_stock(db, visit, doctor, patient, pharmacy):
    consult(doctor, visit)
    (row,) = pharmacy.get("/api/pharmacy/prescriptions").json()
    good, expired, other = (batch(db, n).id for n in ("PC-01", "CZ-01", "CZ-02"))

    def give(batch_id, quantity=10, prescription=None, **extra):
        return pharmacy.post("/api/pharmacy/dispense", json={
            "prescription_id": prescription or row["id"], "batch_id": batch_id, "quantity": quantity,
            "completes": False, **extra})

    assert give(good, prescription=9999).status_code == 404
    assert give(expired, confirm_name_differs=True).status_code == 409
    assert give(other).status_code == 409  # a different medicine, unconfirmed
    assert give(good, 501).status_code == 409
    assert give(good, 0).status_code == 422
    assert batch(db, "PC-01").quantity == 500
    assert give(good, 10).status_code == 201
    assert give(good, 5, completes=True).status_code == 201
    assert give(good, 1).status_code == 409
    assert batch(db, "PC-01").quantity == 485
    assert pharmacy.get("/api/pharmacy/prescriptions").json() == []
    assert [d["quantity"] for d in patient.get("/api/care").json()["dispensed"]] == [5, 10]


def test_two_counters_cannot_take_stock_below_zero(db, visit, doctor):
    consult(doctor, visit)
    medicine = db.scalar(select(Medicine).where(Medicine.name == "Paracetamol 500 mg"))
    last = Batch(medicine_id=medicine.id, batch_no="LAST", expires_on=datetime.now(tz()).date(), quantity=10)
    db.add(last)
    db.commit()
    counters = [signed_in("pharmacy@demo.example.com") for _ in range(5)]
    prescription = counters[0].get("/api/pharmacy/prescriptions").json()[0]["id"]
    body = {"prescription_id": prescription, "batch_id": last.id, "quantity": 4, "completes": False}
    with ThreadPoolExecutor(5) as pool:
        codes = sorted(pool.map(lambda c: c.post("/api/pharmacy/dispense", json=body).status_code, counters))
    assert codes == [201, 201, 409, 409, 409]
    assert batch(db, "LAST").quantity == 2


def test_stock_is_received_by_batch(pharmacy, db):
    good = {"medicine": "paracetamol  500 MG", "unit": "tablet", "batch_no": "PC-01", "quantity": 5,
            "expires_on": batch(db, "PC-01").expires_on.isoformat()}
    assert pharmacy.post("/api/pharmacy/stock", json=good).status_code == 201
    assert batch(db, "PC-01").quantity == 505
    assert pharmacy.post("/api/pharmacy/stock", json={**good, "expires_on": "2099-01-01"}).status_code == 409
    assert pharmacy.post("/api/pharmacy/stock", json={**good, "expires_on": "2000-01-01"}).status_code == 422


def test_orders_are_refused_when_the_laboratory_is_switched_off(visit, doctor, lab, monkeypatch):
    monkeypatch.setattr(get_settings(), "features", "pharmacy")
    assert doctor.post(f"/api/doctor/appointments/{visit}/orders", json={"test_code": "cbc"}).status_code == 404
    assert doctor.get("/api/doctor/tests").json() == []
    assert lab.get("/api/lab/orders").status_code == 404

"""Registers, scribe, comparison, library, monitors, video visits and reminders."""
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select

from app.models import Admission, Appointment, Bed, Doctor, Notification, Patient
from app.services import reminders
from scripts.seed import ROOT

from .conftest import book, free_slot, signed_in

SAMPLE = "Doctor: What brings you in?\nPatient: A cough for 5 days.\nDoctor: Come back in 7 days."


def who(name):
    return signed_in(f"{name}@demo.example.com")


def booked(patient, doctor_id):
    return book(patient, doctor_id, free_slot(patient, doctor_id)).json()


def add(c, kind, data, patient_id=None):
    return c.post(f"/api/registers/{kind}", json={"patient_id": patient_id, "data": data})


def move(c, item, status, note=""):
    return c.post(f"/api/registers/items/{item}/move", json={"status": status, "note": note})


def test_certificate_is_shown_to_the_patient_only_once_issued(patient, doctor, other_doctor, doctor_id):
    appt = booked(patient, doctor_id)
    data = {"title": "Fitness", "body": "Seen today."}
    assert add(other_doctor, "certificate", data, appt["patient_id"]).status_code == 404  # not their patient
    item = add(doctor, "certificate", data, appt["patient_id"]).json()["id"]
    assert patient.get("/api/registers/mine").json() == []
    assert move(other_doctor, item, "issued").status_code == 404
    assert move(doctor, item, "issued").status_code == 200
    assert patient.get("/api/registers/mine").json()[0]["status"] == "issued"
    assert move(doctor, item, "draft").status_code == 409


def test_an_access_drill_opens_nothing(patient, doctor, doctor_id):
    appt = booked(patient, doctor_id)
    item = add(doctor, "access_drill", {"reason": "Drill"}, appt["patient_id"]).json()["id"]
    assert doctor.get(f"/api/doctor/patients/{appt['patient_id']}").json()["records_shared"] is False
    assert move(who("admin"), item, "reviewed").status_code == 200
    assert patient.get("/api/registers/mine").json() == []


def test_theatre_cannot_be_double_booked(patient, doctor, doctor_id):
    appt = booked(patient, doctor_id)
    data = {"theatre": "Theatre 1", "procedure": "Minor", "starts_at": "2030-01-01T10:00", "minutes": "60"}
    assert add(doctor, "theatre", data, appt["patient_id"]).status_code == 201
    assert add(doctor, "theatre", {**data, "starts_at": "2030-01-01T10:30"}, appt["patient_id"]).status_code == 409
    assert add(doctor, "theatre", {**data, "starts_at": "2030-01-01T11:00"}, appt["patient_id"]).status_code == 201
    assert add(doctor, "theatre", {**data, "theatre": "Roof"}, appt["patient_id"]).status_code == 422


def test_blood_is_issued_only_from_unexpired_units_of_exactly_that_group(patient, doctor, doctor_id):
    appt, lab = booked(patient, doctor_id), who("lab")
    later = (date.today() + timedelta(days=20)).isoformat()
    unit = {"unit_no": "U1", "group": "O-", "expires_on": later}
    assert add(lab, "blood_unit", unit).status_code == 201
    assert add(lab, "blood_unit", unit).status_code == 409
    assert add(lab, "blood_unit", {**unit, "unit_no": "U2", "expires_on": "2000-01-01"}).status_code == 422
    other = add(doctor, "blood_request", {"group": "A+", "units": "1"}, appt["patient_id"]).json()["id"]
    assert move(lab, other, "issued").status_code == 409  # an O- unit is not silently substituted
    exact = add(doctor, "blood_request", {"group": "O-", "units": "1"}, appt["patient_id"]).json()["id"]
    assert move(lab, exact, "issued").status_code == 200
    assert lab.get("/api/registers/blood_unit").json()[0]["status"] == "issued"


def test_an_ambulance_cannot_be_sent_twice_and_orders_need_another_person():
    desk, admin, nurse = who("reception"), who("admin"), who("nurse")
    trip = {"vehicle": "Ambulance 1", "pickup": "Station road", "caller": "desk"}
    first, second = (add(desk, "ambulance", trip).json()["id"] for _ in range(2))
    assert move(desk, first, "dispatched").status_code == 200
    assert move(desk, second, "dispatched").status_code == 409
    order = add(nurse, "procurement", {"item": "Gloves", "quantity": "10", "reason": "Low"}).json()["id"]
    assert move(nurse, order, "approved").status_code == 409
    assert move(admin, order, "approved").status_code == 200
    assert move(nurse, order, "received").status_code == 200
    report = add(nurse, "incident", {"place": "Ward", "description": "Spill"}).json()["id"]
    assert desk.get("/api/registers/incident").json() == []  # another person's report
    assert move(admin, report, "under_review").status_code == 200
    assert move(admin, report, "closed").status_code == 422
    assert move(admin, report, "closed", "Floor cleaned").status_code == 200


def test_scribe_needs_consent_and_approval_fills_only_the_draft(patient, doctor, doctor_id):
    appt = booked(patient, doctor_id)
    url = f"/api/doctor/appointments/{appt['id']}/scribe"
    assert doctor.post(url, json={"transcript": SAMPLE}).status_code == 409
    consent = patient.post("/api/consents", json={"doctor_id": doctor_id, "purpose": "scribe"}).json()["id"]
    made = doctor.post(url, json={"transcript": SAMPLE}).json()
    assert "A cough for 5 days." in made["notes"] and made["status"] == "draft"
    workspace = f"/api/doctor/appointments/{appt['id']}/workspace"
    assert doctor.get(workspace).json()["draft"] is None
    assert doctor.post(url + "/approve", json={"notes": "Checked note", "patient_summary": ""}).status_code == 200
    assert doctor.get(workspace).json()["draft"]["notes"] == "Checked note"
    assert patient.get("/api/consultations").json() == []  # nothing is signed
    patient.post(f"/api/consents/{consent}/revoke")
    assert doctor.post(url, json={"transcript": SAMPLE}).status_code == 409


def test_reports_are_compared_value_by_value(patient, doctor, doctor_id):
    report = (ROOT / "data" / "synthetic_seed_data" / "sample_lab_report.pdf").read_bytes()
    for name in ("first.pdf", "second.pdf"):
        assert patient.post("/api/records", files={"file": (name, report, "application/pdf")}).status_code == 201
    rows = patient.get("/api/comparison").json()
    sugar = next(r for r in rows if r["name"] == "Fasting Glucose")
    assert [(v["value"], v["page"]) for v in sugar["values"]] == [("96", 1), ("96", 1)]
    appt = booked(patient, doctor_id)
    url = f"/api/doctor/patients/{appt['patient_id']}/comparison"
    assert doctor.get(url).status_code == 403
    patient.post("/api/consents", json={"doctor_id": doctor_id, "purpose": "records"})
    assert doctor.get(url).json()[0]["values"]


def test_only_approved_sources_are_searched(doctor):
    admin = who("admin")
    source = admin.post("/api/library", json={
        "title": "Ward hygiene note", "publisher": "Demo Hospital", "licence": "written for this demo",
        "body": "Hand washing before and after touching a patient lowers the spread of infection."}).json()["id"]
    query = {"q": "hand washing infection"}
    assert doctor.get("/api/library/search", params=query).json() == []
    assert admin.post(f"/api/library/{source}/approve").status_code == 200
    assert doctor.get("/api/library/search", params=query).json()[0]["source_id"] == source
    admin.post(f"/api/library/{source}/withdraw")
    assert doctor.get("/api/library/search", params=query).json() == []


def test_monitors_are_simulated_and_stable(patient, doctor, doctor_id, db):
    appt, nurse = booked(patient, doctor_id), who("nurse")
    stay = Admission(appointment_id=appt["id"], patient_id=appt["patient_id"], bed_id=db.scalar(select(Bed.id)))
    db.add(stay)
    db.commit()
    url = f"/api/nursing/admissions/{stay.id}/monitors"
    assert nurse.post(url, json={"device": "pulse"}).status_code == 201
    assert nurse.post(url, json={"device": "pulse"}).status_code == 409
    seen = nurse.get(url).json()[0]
    assert seen["simulated"] and seen["readings"] == doctor.get(
        f"/api/doctor/admissions/{stay.id}/monitors").json()[0]["readings"]
    assert nurse.post(f"/api/nursing/monitors/{seen['id']}/stop").status_code == 200


def test_video_visit_is_only_for_the_two_people_in_it(patient, doctor, other_doctor, doctor_id):
    appt = booked(patient, doctor_id)
    url = f"/api/appointments/{appt['id']}/call"
    assert other_doctor.get(url).status_code == 404
    assert patient.post(url, json={"kind": "join"}).status_code == 201
    assert doctor.get(url).json()["signals"][0]["kind"] == "join"
    assert patient.get(url).json()["signals"] == []  # never your own
    assert patient.post(url, json={"kind": "offer", "payload": "x"}).status_code == 409
    patient.post(f"/api/appointments/{appt['id']}/cancel")
    assert doctor.post(url, json={"kind": "join"}).status_code == 409


def test_reminder_is_sent_once(db):
    start = datetime.now(timezone.utc) + timedelta(hours=3)
    db.add(Appointment(patient_id=db.scalar(select(Patient.id)), doctor_id=db.scalar(select(Doctor.id)),
                       starts_at=start, ends_at=start + timedelta(minutes=20), reason=""))
    db.commit()
    assert (reminders.send_due(db), reminders.send_due(db)) == (1, 0)
    assert len(db.scalars(select(Notification).where(Notification.message.startswith("Reminder"))).all()) == 1


def test_departments_can_be_changed_and_used_ones_are_kept():
    admin = who("admin")
    made = admin.post("/api/admin/departments", json={"name": "Temporary"}).json()["id"]
    assert admin.put(f"/api/admin/departments/{made}", json={"name": "Renamed"}).status_code == 200
    assert admin.delete(f"/api/admin/departments/{made}").status_code == 200
    assert admin.delete("/api/admin/departments/1").status_code == 409

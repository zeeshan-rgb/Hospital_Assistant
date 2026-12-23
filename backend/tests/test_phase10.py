from datetime import datetime, timedelta, timezone

from app.models import AIMessage, AISession, AuditLog
from app.services.retention import purge

from .conftest import book, client, free_slot, register
from .test_assistant import ask
from .test_records import upload

OLD, NEW = "another-long-password", "Another-Long-Pass-7"  # OLD is what register() sets


def login(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_changing_the_password_signs_out_other_sessions():
    mine = register("change@demo.example.com")
    email = "change@demo.example.com"
    other = client()
    assert login(other, email, OLD).status_code == 200
    assert mine.post("/api/auth/password", json={"current_password": "wrong-one", "password": NEW}).status_code == 403
    assert mine.post("/api/auth/password", json={"current_password": OLD, "password": "short"}).status_code == 422
    assert mine.post("/api/auth/password", json={"current_password": OLD, "password": NEW}).status_code == 200
    assert mine.get("/api/auth/me").status_code == 200  # this browser stays signed in
    assert other.get("/api/auth/me").status_code == 401
    assert login(other, email, OLD).status_code == 401
    assert login(other, email, NEW).status_code == 200


def test_reset_link_works_once_and_is_not_a_session(admin, patient):
    user = register("forgot@demo.example.com")
    uid = user.get("/api/auth/me").json()["id"]
    assert patient.post(f"/api/admin/users/{uid}/reset-code").status_code == 403
    code = admin.post(f"/api/admin/users/{uid}/reset-code").json()["code"]
    intruder = register("intruder@demo.example.com")
    intruder.cookies.clear()
    intruder.cookies.set("session", code)
    assert intruder.get("/api/auth/me").status_code == 401  # a reset code cannot be used to sign in
    session = user.cookies.get("session")
    assert intruder.post("/api/auth/reset", json={"code": session, "password": NEW}).status_code == 400
    assert intruder.post("/api/auth/reset", json={"code": code, "password": NEW}).status_code == 200
    assert intruder.post("/api/auth/reset", json={"code": code, "password": NEW}).status_code == 400
    assert user.get("/api/auth/me").status_code == 401
    assert login(intruder, "forgot@demo.example.com", NEW).status_code == 200


def test_administrator_accounts_cannot_be_reset_from_the_screen(admin):
    uid = admin.get("/api/auth/me").json()["id"]
    assert admin.post(f"/api/admin/users/{uid}/reset-code").status_code == 403


def test_upload_without_a_declared_length_is_refused(patient):
    reply = patient.post("/api/auth/logout", content=iter([b"x" * 10]))
    assert reply.status_code == 411


def test_retention_counts_first_and_deletes_only_old_rows(db, patient):
    ask(patient, "What is TSH?")
    ask(patient, "What is a fever?")
    old = db.query(AISession).order_by(AISession.id).first()
    past = datetime.now(timezone.utc) - timedelta(days=100)
    old.created_at = past
    db.query(AIMessage).filter(AIMessage.session_id == old.id).update({"created_at": past})
    db.add(AuditLog(action="old.event", created_at=past))
    db.commit()
    assert purge(db, 90, 90) == {"conversations": 1, "audit_entries": 1}
    assert db.query(AISession).count() == 2
    purge(db, 90, 90, apply=True)
    assert db.query(AISession).count() == 1 and purge(db, 90, 90) == {"conversations": 0, "audit_entries": 0}


def test_fhir_export_holds_only_the_patients_own_data(patient, doctor_id):
    upload(patient)
    book(patient, doctor_id, free_slot(patient, doctor_id))
    data = patient.get("/api/export/fhir").json()
    assert data["resourceType"] == "Bundle"
    by_type = [e["resource"]["resourceType"] for e in data["entry"]]
    assert by_type.count("Observation") == 6 and by_type.count("Appointment") == 1
    sample = next(e["resource"] for e in data["entry"] if e["resource"]["resourceType"] == "Observation")
    assert sample["valueQuantity"] == {"value": 13.4, "unit": "g/dL"} and sample["status"] == "preliminary"
    stranger = register("fhir.other@demo.example.com").get("/api/export/fhir").json()
    assert [e["resource"]["resourceType"] for e in stranger["entry"]] == ["Patient"]

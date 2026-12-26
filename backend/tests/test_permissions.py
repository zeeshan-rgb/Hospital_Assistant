"""Every route against every role. A new route fails here until someone decides who may call it."""
import pytest

from app.config import get_settings
from app.main import app
from app.permissions import ROLES, STAFF_ROLES
from scripts.seed import ROOT, STAFF

from .conftest import book, client, free_slot, signed_in

EVERYONE = set(ROLES)  # signed in is enough; the handler limits the rows to the caller
PUBLIC = {"/api/health", "/api/auth/register", "/api/auth/login", "/api/auth/reset"}
EMAILS = {"patient": "patient@demo.example.com", "doctor": "asha@demo.example.com",
          "admin": "admin@demo.example.com", **{role: email for email, _, role in STAFF}}


def allowed(method: str, path: str) -> set[str]:
    staff = {"doctor", "admin", "nurse", "receptionist", "lab_technician", "pharmacist", "billing_officer",
             "operations_manager"}
    if path == "/api/registers/mine" or path == "/api/comparison":
        return {"patient"}
    if path.startswith("/api/registers"):
        return staff
    if path.startswith("/api/library"):
        return {"doctor", "admin"} if method == "GET" else {"admin"}
    if "/call" in path:
        return {"patient", "doctor"}
    if method == "POST" and path == "/api/appointments":
        return {"patient"}
    if method == "GET" and path.startswith("/api/records/{record_id}"):
        return {"patient", "doctor"}  # reading a record; changing one is for its owner
    if path in ("/api/admin/stats", "/api/admin/analytics", "/api/admin/careflow/simulate"):
        return {"admin", "operations_manager"}
    if path.startswith("/api/admin/twin"):
        return {"admin", "operations_manager"}
    if path.startswith("/api/admin/"):
        return {"admin"}
    if path.startswith("/api/doctor/"):  # "/api/doctors" is the public directory below
        return {"doctor"}
    if path.startswith("/api/reception/"):
        return {"receptionist"}
    if path.startswith("/api/billing/"):
        return {"billing_officer"}
    if path.startswith("/api/family"):
        return {"caregiver"}
    if path.startswith("/api/caregivers") or path == "/api/bills":
        return {"patient"}
    if path.startswith("/api/nursing/"):
        return {"nurse"}
    if path.startswith("/api/lab/"):
        return {"lab_technician"}
    if path.startswith("/api/pharmacy/"):
        return {"pharmacist"}
    if path == "/api/care":
        return {"patient"}
    if path == "/api/queue/board":
        return {"receptionist", "nurse"}
    if path == "/api/visits/today":
        return {"patient"}
    if path.endswith("/reschedule"):
        return {"patient", "admin"}
    if path.startswith("/api/appointments"):
        return {"patient", "doctor", "admin"}
    if path.startswith(("/api/records", "/api/assistant/", "/api/consents", "/api/profile", "/api/consultations",
                        "/api/reminders", "/api/timeline", "/api/care-team", "/api/handovers", "/api/export",
                        "/api/account")):
        return {"patient"}
    if path.startswith(("/api/auth/", "/api/departments", "/api/doctors", "/api/notifications")):
        return EVERYONE
    raise AssertionError(f"Decide who may call {path} and add it here")


ROUTES = sorted((method.upper(), path) for path, operations in app.openapi()["paths"].items()
                for method in operations if path not in PUBLIC)


def test_every_role_has_a_test_account():
    assert set(EMAILS) == set(ROLES) and set(STAFF_ROLES) == {role for _, _, role in STAFF}


@pytest.mark.parametrize("role", list(ROLES))
def test_role_is_refused_everything_it_was_not_given(role, patient, doctor_id):
    report = (ROOT / "data" / "synthetic_seed_data" / "sample_lab_report.pdf").read_bytes()
    assert patient.post("/api/records", files={"file": ("r.pdf", report, "application/pdf")}).json()["id"] == 1
    assert book(patient, doctor_id, free_slot(patient, doctor_id)).status_code == 201
    caller = signed_in(EMAILS[role])
    for method, path in ROUTES:
        if role in allowed(method, path):
            continue
        url = path
        for name in ("appointment_id", "patient_id", "record_id", "session_id", "message_id", "consent_id",
                     "doctor_id", "user_id", "visit_id", "order_id", "admission_id", "invoice_id", "line_id", "grant_id", "run_id", "number", "index",
                     "item_id", "name", "source_id", "action", "monitor_id", "department_id"):
            url = url.replace("{" + name + "}", "1")
        response = caller.request(method, url, json={}, params={"q": "haemoglobin"} if url.endswith("/search") else None)
        # a record is "not found" rather than "forbidden", so that ids cannot be probed
        expected = 404 if method == "GET" and path.startswith("/api/records/{record_id}") else 403
        assert response.status_code == expected, f"{role} {method} {path} -> {response.status_code}"
    assert client().get("/api/auth/me").status_code == 401


def test_new_roles_cannot_see_or_cancel_appointments(patient, doctor_id):
    appointment = book(patient, doctor_id, free_slot(patient, doctor_id)).json()
    nurse = signed_in(EMAILS["nurse"])
    assert nurse.get("/api/appointments").status_code == 403
    assert nurse.post(f"/api/appointments/{appointment['id']}/cancel").status_code == 403
    assert patient.get("/api/appointments").json()[0]["status"] == "booked"


def test_switched_off_module_is_refused_by_the_api(monkeypatch, admin):
    desk = signed_in(EMAILS["receptionist"])
    assert desk.get("/api/reception/today").status_code == 200
    monkeypatch.setattr(get_settings(), "features", "operations")
    assert desk.get("/api/reception/today").status_code == 404
    assert desk.get("/api/auth/me").json()["module_enabled"] is False
    assert signed_in(EMAILS["operations_manager"]).get("/api/admin/analytics").status_code == 200
    refused = admin.post("/api/admin/users", json={"email": "n@demo.example.com", "full_name": "New Nurse",
                                                   "role": "nurse"})
    assert refused.status_code == 422


def test_administrator_creates_staff_who_set_their_own_password(admin, patient):
    body = {"email": "New.Nurse@demo.example.com", "full_name": "New Nurse", "role": "nurse"}
    assert patient.post("/api/admin/users", json=body).status_code == 403
    for role in ("admin", "doctor", "patient"):
        assert admin.post("/api/admin/users", json={**body, "role": role}).status_code == 422
    created = admin.post("/api/admin/users", json=body)
    assert created.status_code == 201, created.text
    assert admin.post("/api/admin/users", json=body).status_code == 409
    nurse = client()
    assert nurse.post("/api/auth/reset", json={"code": created.json()["code"],
                                               "password": "a-long-nurse-password"}).status_code == 200
    signed = nurse.post("/api/auth/login", json={"email": body["email"], "password": "a-long-nurse-password"})
    assert signed.json()["role"] == "nurse"


def test_front_desk_sees_today_without_the_reason(db):
    from datetime import datetime, timedelta

    from sqlalchemy import select

    from app.models import Appointment, Doctor, Patient
    from app.services.appointments import tz

    now = datetime.now(tz()).replace(hour=9, minute=0, second=0, microsecond=0)
    db.add(Appointment(patient_id=db.scalar(select(Patient.id)), doctor_id=db.scalar(select(Doctor.id)),
                       starts_at=now, ends_at=now + timedelta(minutes=20), reason="private reason"))
    db.commit()
    rows = signed_in(EMAILS["receptionist"]).get("/api/reception/today")
    assert [r["patient"] for r in rows.json()] == ["Demo Patient"] and "private reason" not in rows.text

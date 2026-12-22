from sqlalchemy import select

from app.models import AuditLog

from .conftest import book, client, free_slot, register, signed_in


def test_anonymous_is_rejected():
    for path in ("/api/auth/me", "/api/appointments", "/api/records", "/api/admin/stats", "/api/doctors"):
        assert client().get(path).status_code == 401, path


def test_roles_are_enforced(patient, doctor, admin):
    assert patient.get("/api/admin/stats").status_code == 403
    assert patient.get("/api/doctor/patients").status_code == 403
    assert doctor.get("/api/admin/users").status_code == 403
    assert doctor.get("/api/records").status_code == 403
    assert admin.get("/api/records").status_code == 403
    assert admin.get("/api/admin/stats").status_code == 200


def test_session_cookie_flags():
    c = client()
    r = c.post("/api/auth/login", json={"email": "patient@demo.example.com", "password": "Demo-Pass-2026!"})
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie


def test_write_without_custom_header_is_blocked(patient):
    patient.headers.pop("x-requested-with")
    assert patient.post("/api/assistant/sessions").status_code == 403


def test_logout_revokes_the_token(patient):
    token = patient.cookies.get("session")
    assert patient.post("/api/auth/logout").status_code == 200
    stolen = client()
    stolen.cookies.set("session", token)
    assert stolen.get("/api/auth/me").status_code == 401


def test_bad_password_duplicate_email_and_privacy_notice():
    bad = client().post("/api/auth/login", json={"email": "patient@demo.example.com", "password": "nope"})
    assert bad.status_code == 401
    body = {"email": "patient@demo.example.com", "password": "another-long-password", "full_name": "Copy",
            "accept_privacy": True}
    assert client().post("/api/auth/register", json=body).status_code == 409
    body |= {"email": "new@demo.example.com", "accept_privacy": False}
    assert client().post("/api/auth/register", json=body).status_code == 422


def test_nobody_can_register_as_admin():
    body = {"email": "x@demo.example.com", "password": "another-long-password", "full_name": "X Person",
            "role": "admin", "accept_privacy": True}
    assert client().post("/api/auth/register", json=body).status_code == 422


def test_login_is_rate_limited():
    codes = [client().post("/api/auth/login", json={"email": "a@demo.example.com", "password": "x"}).status_code
             for _ in range(12)]
    assert codes[-1] == 429


def test_new_doctor_needs_approval(admin):
    newcomer = register("new.doc@demo.example.com", "doctor")
    assert newcomer.get("/api/doctor/patients").status_code == 403
    users = admin.get("/api/admin/users").json()
    row = next(u for u in users if u["email"] == "new.doc@demo.example.com")
    assert admin.post(f"/api/admin/doctors/{row['doctor_id']}/approve").status_code == 200
    assert newcomer.get("/api/doctor/patients").status_code == 200


def test_deactivated_user_is_signed_out(admin, patient):
    me = patient.get("/api/auth/me").json()
    assert admin.post(f"/api/admin/users/{me['id']}/active", json={"is_active": False}).status_code == 200
    assert patient.get("/api/auth/me").status_code == 401


def test_patients_cannot_see_each_others_data(patient, doctor_id):
    appt = book(patient, doctor_id, free_slot(patient, doctor_id)).json()
    stranger = register("stranger@demo.example.com")
    assert stranger.get("/api/appointments").json() == []
    assert stranger.post(f"/api/appointments/{appt['id']}/cancel").status_code == 404
    session = patient.post("/api/assistant/sessions").json()["id"]
    assert stranger.get(f"/api/assistant/sessions/{session}/messages").status_code == 404
    assert stranger.delete(f"/api/assistant/sessions/{session}").status_code == 404


def test_doctor_sees_only_own_patients(patient, doctor, other_doctor, doctor_id):
    appt = book(patient, doctor_id, free_slot(patient, doctor_id)).json()
    pid = appt["patient_id"]
    assert doctor.get(f"/api/doctor/patients/{pid}").status_code == 200
    assert other_doctor.get(f"/api/doctor/patients/{pid}").status_code == 404
    assert other_doctor.post(f"/api/appointments/{appt['id']}/cancel").status_code == 404


def test_actions_are_audited(db, patient, doctor_id):
    book(patient, doctor_id, free_slot(patient, doctor_id))
    actions = set(db.scalars(select(AuditLog.action)))
    assert {"login.succeeded", "appointment.booked"} <= actions


def test_export_and_account_deletion(patient):
    assert patient.get("/api/export").json()["profile"]["email"] == "patient@demo.example.com"
    assert patient.delete("/api/account").status_code == 200
    r = client().post("/api/auth/login", json={"email": "patient@demo.example.com", "password": "Demo-Pass-2026!"})
    assert r.status_code == 401
    assert signed_in("admin@demo.example.com").get("/api/admin/stats").json()["patients"] == 0

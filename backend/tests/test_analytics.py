from datetime import datetime, timedelta, timezone

from .conftest import book, free_slot
from .test_assistant import ask


def around():
    today = datetime.now(timezone.utc).date()
    return {"from": (today - timedelta(days=1)).isoformat(), "to": (today + timedelta(days=20)).isoformat()}


def test_figures_match_what_was_booked(admin, patient, doctor_id):
    empty = admin.get("/api/admin/analytics", params=around()).json()
    assert empty["totals"]["appointments"] == 0 and empty["totals"]["cancellation_rate"] is None
    assert empty["totals"]["utilization"] == 0 and empty["departments"] == []

    first = book(patient, doctor_id, free_slot(patient, doctor_id, 0, days=2)).json()
    book(patient, doctor_id, free_slot(patient, doctor_id, 0, days=2))
    patient.post(f"/api/appointments/{first['id']}/cancel")
    data = admin.get("/api/admin/analytics", params=around()).json()
    totals = data["totals"]
    assert (totals["appointments"], totals["booked"], totals["cancelled"]) == (2, 1, 1)
    assert totals["cancellation_rate"] == 0.5
    mine = next(d for d in data["doctors"] if d["appointments"])
    assert mine["booked_minutes"] == 20 and mine["utilization"] == round(20 / mine["offered_minutes"], 4)
    assert sum(d["appointments"] for d in data["daily"]) == 1 == sum(h["appointments"] for h in data["hours"])
    assert len(data["daily"]) == 22


def test_department_filter_and_bad_ranges(admin, patient, doctor_id):
    book(patient, doctor_id, free_slot(patient, doctor_id, days=2))
    departments = {d["name"]: d["id"] for d in admin.get("/api/departments").json()}
    other = admin.get("/api/admin/analytics", params={**around(), "department_id": departments["Cardiology"]}).json()
    assert other["totals"]["appointments"] == 0 and {d["department"] for d in other["doctors"]} == {"Cardiology"}
    for bad in ({"from": "2026-05-02", "to": "2026-05-01"}, {"from": "2020-01-01", "to": "2026-01-01"},
                {"from": "0001-01-01", "to": "0001-01-02"}):
        assert admin.get("/api/admin/analytics", params=bad).status_code == 422


def test_assistant_counts_hold_no_message_text(admin, patient):
    ask(patient, "What is TSH?")
    ask(patient, "I have chest pain")
    use = admin.get("/api/admin/analytics").json()["assistant"]
    assert use["replies"] == 2 and use["kinds"] == {"answer": 1, "emergency": 1}
    assert "TSH" not in str(use)


def test_only_administrators_see_it(patient, doctor):
    assert patient.get("/api/admin/analytics").status_code == 403
    assert doctor.get("/api/admin/analytics").status_code == 403

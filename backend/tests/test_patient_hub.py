from .conftest import book, free_slot, register


def test_timeline_names_the_source_of_each_entry(patient, doctor_id):
    assert book(patient, doctor_id, free_slot(patient, doctor_id)).status_code == 201
    assert patient.post("/api/handovers", json={"doctor_id": doctor_id, "summary": "Headache for two days"}).status_code == 201
    events = patient.get("/api/timeline").json()
    by_type = {e["type"]: e for e in events}
    assert by_type["appointment"]["source"] == "Hospital booking system"
    assert by_type["summary"]["source"] == "Written by you"
    assert all(e["key"] and e["at"] for e in events)
    assert [e["at"] for e in events] == sorted((e["at"] for e in events), reverse=True)


def test_care_team_follows_appointments_and_consent(patient, doctor_id):
    assert patient.get("/api/care-team").json() == []
    appt = book(patient, doctor_id, free_slot(patient, doctor_id)).json()
    patient.post("/api/consents", json={"doctor_id": doctor_id, "purpose": "records"})
    (member,) = patient.get("/api/care-team").json()
    assert member["name"] == "Dr. Asha Rao" and member["shares"] == ["records"]
    assert member["next_visit"] and member["last_visit"] is None
    patient.post(f"/api/appointments/{appt['id']}/cancel")
    assert patient.get("/api/care-team").json() == []


def test_hub_data_stays_with_its_owner(patient, doctor, doctor_id):
    book(patient, doctor_id, free_slot(patient, doctor_id))
    stranger = register("hub.other@demo.example.com")
    assert stranger.get("/api/timeline").json() == [] and stranger.get("/api/care-team").json() == []
    assert doctor.get("/api/care-team").status_code == 403

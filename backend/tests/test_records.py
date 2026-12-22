import io

from reportlab.pdfgen import canvas

from app.services.reports import parse_line
from scripts.seed import ROOT, SAMPLE_ROWS

from .conftest import book, free_slot, register

SAMPLE = ROOT / "data" / "synthetic_seed_data" / "sample_lab_report.pdf"


def upload(c, data=None, name="lab.pdf"):
    return c.post("/api/records", files={"file": (name, data or SAMPLE.read_bytes(), "application/pdf")})


def test_every_value_matches_the_source(patient):
    r = upload(patient)
    assert r.status_code == 201, r.text
    body = r.json()
    got = [(t["name"], t["value"], t["unit"], t["reference_range"]) for t in body["extracted"]["tests"]]
    assert got == SAMPLE_ROWS
    assert body["extracted"]["report_date"] == "20-12-2026"
    assert body["status"] == "extracted"


def test_missing_fields_are_flagged_not_guessed():
    row = parse_line("Haemoglobin 13.4 g/dL", 1, ocr=False)
    assert row["reference_range"] == "" and row["missing"] == ["range"] and row["confidence"] == "medium"
    assert parse_line("Age 30 years", 1, ocr=False) is None
    assert parse_line("Please visit again in 2 weeks", 1, ocr=False) is None


def test_non_pdf_oversized_and_damaged_files_are_refused(patient):
    assert upload(patient, b"<html></html>").status_code == 415
    assert upload(patient, b"%PDF-1.7 garbage").status_code == 422
    assert upload(patient, b"%PDF-" + b"0" * (10 * 1024 * 1024 + 10)).status_code == 413


def test_scanned_page_is_reported_not_invented(patient):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer)
    c.rect(50, 50, 100, 100, fill=1)
    c.save()
    body = upload(patient, buffer.getvalue()).json()
    assert body["extracted"]["tests"] == [] and body["extracted"]["warnings"]


def test_path_in_file_name_is_only_a_label(patient):
    assert upload(patient, name="../../evil.pdf").status_code == 201


def test_doctor_needs_both_appointment_and_consent(patient, doctor, other_doctor, doctor_id):
    record = upload(patient).json()
    url = f"/api/records/{record['id']}"
    assert register("s@demo.example.com").get(url + "/file").status_code == 404
    assert doctor.get(url).status_code == 404
    appt = book(patient, doctor_id, free_slot(patient, doctor_id)).json()
    assert doctor.get(url).status_code == 404  # appointment alone is not enough
    consent = patient.post("/api/consents", json={"doctor_id": doctor_id, "purpose": "records"}).json()
    assert doctor.get(url + "/file").content.startswith(b"%PDF-")
    assert other_doctor.get(url).status_code == 404
    assert doctor.get(f"/api/doctor/patients/{appt['patient_id']}").json()["records"]
    patient.post(f"/api/consents/{consent['id']}/revoke")
    assert doctor.get(url).status_code == 404
    assert doctor.get(f"/api/doctor/patients/{appt['patient_id']}").json()["records"] == []


def test_explanations_cite_sources_without_judging(patient):
    record = upload(patient).json()
    body = patient.get(f"/api/records/{record['id']}/explain").json()
    by_name = {i["name"]: i for i in body["items"]}
    assert "oxygen" in by_name["Haemoglobin"]["explanation"]
    assert by_name["Serum Creatinine"]["reference"]["title"]
    text = str(body).lower()
    assert "abnormal" not in text and "you have" not in text


def test_owner_can_delete(patient):
    record = upload(patient).json()
    assert patient.delete(f"/api/records/{record['id']}").status_code == 200
    assert patient.get("/api/records").json() == []

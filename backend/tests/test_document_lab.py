from .conftest import book, free_slot, register
from .test_records import upload


def test_page_image_and_search_locate_values(patient):
    record = upload(patient).json()
    url = f"/api/records/{record['id']}"
    image = patient.get(f"{url}/pages/1")
    assert image.status_code == 200 and image.content.startswith(b"\x89PNG")
    assert patient.get(f"{url}/pages/9").status_code == 404
    (hit,) = patient.get(f"{url}/search", params={"q": "haemoglobin"}).json()
    row = record["extracted"]["tests"][0]["box"]
    assert hit["page"] == 1 and row[1] - 0.01 <= hit["box"][1] <= row[3]


def test_review_keeps_the_extracted_value(patient):
    record = upload(patient).json()
    url = f"/api/records/{record['id']}/tests/0/review"
    assert patient.put(url, json={"status": "corrected"}).status_code == 422
    test = patient.put(url, json={"status": "corrected", "value": "13.6"}).json()["extracted"]["tests"][0]
    assert test["value"] == "13.4" and test["review"] == {"status": "corrected", "value": "13.6"}
    again = patient.post(f"/api/records/{record['id']}/reprocess").json()["extracted"]["tests"][0]
    assert again["review"]["value"] == "13.6"
    cleared = patient.put(url, json={"status": "clear"}).json()["extracted"]["tests"][0]
    assert "review" not in cleared
    assert patient.put(f"/api/records/{record['id']}/tests/99/review", json={"status": "confirmed"}).status_code == 404


def test_only_the_owner_reviews_and_strangers_see_nothing(patient, doctor, doctor_id):
    record = upload(patient).json()
    url = f"/api/records/{record['id']}"
    stranger = register("lab.other@demo.example.com")
    for path in ("/pages/1", "/search?q=haemoglobin"):
        assert stranger.get(url + path).status_code == 404
        assert doctor.get(url + path).status_code == 404
    assert stranger.put(url + "/tests/0/review", json={"status": "confirmed"}).status_code == 404
    book(patient, doctor_id, free_slot(patient, doctor_id))
    patient.post("/api/consents", json={"doctor_id": doctor_id, "purpose": "records"})
    assert doctor.get(url + "/pages/1").status_code == 200
    assert doctor.put(url + "/tests/0/review", json={"status": "confirmed"}).status_code == 403

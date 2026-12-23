"""A patient's own data shaped as FHIR R4 resources.

This has not been checked with a FHIR validator or against any profile, and uses no code systems
(LOINC, SNOMED), so treat it as a starting point for integration rather than a conformant feed.
"""
import re

STATUS = {"booked": "booked", "completed": "fulfilled", "cancelled": "cancelled"}


def bundle(patient, appointments, records) -> dict:
    who = {"reference": f"Patient/p{patient.id}"}
    person = {"resourceType": "Patient", "id": f"p{patient.id}", "name": [{"text": patient.user.full_name}]}
    if patient.date_of_birth:
        person["birthDate"] = str(patient.date_of_birth)
    if patient.phone:
        person["telecom"] = [{"system": "phone", "value": patient.phone}]
    resources = [person]
    for a in appointments:
        resources.append({
            "resourceType": "Appointment", "id": f"a{a.id}", "status": STATUS[a.status],
            "start": a.starts_at.isoformat(), "end": a.ends_at.isoformat(),
            "participant": [{"actor": who, "status": "accepted"},
                            {"actor": {"display": a.doctor.user.full_name}, "status": "accepted"}]})
    for r in records:
        resources.append({
            "resourceType": "DocumentReference", "id": f"d{r.id}", "status": "current", "subject": who,
            "date": r.uploaded_at.isoformat(),
            "content": [{"attachment": {"contentType": "application/pdf", "title": r.title}}]})
        for n, test in enumerate(r.extracted.get("tests", [])):
            resources.append(observation(f"o{r.id}-{n}", who, r.id, test))
    return {"resourceType": "Bundle", "type": "collection", "entry": [{"resource": x} for x in resources]}


def observation(identifier: str, who: dict, record_id: int, test: dict) -> dict:
    out = {"resourceType": "Observation", "id": identifier,
           "status": "preliminary",  # read from a PDF by software, not issued by a laboratory system
           "code": {"text": test["name"]}, "subject": who,
           "derivedFrom": [{"reference": f"DocumentReference/d{record_id}"}]}
    if re.fullmatch(r"-?\d+(\.\d+)?", test["value"]):
        out["valueQuantity"] = {"value": float(test["value"]), "unit": test["unit"]}
    else:
        out["valueString"] = f"{test['value']} {test['unit']}".strip()
    if test["reference_range"]:
        out["referenceRange"] = [{"text": test["reference_range"]}]
    review = test.get("review") or {}
    if review.get("status") == "corrected":
        out["note"] = [{"text": f"The patient says the report reads {review['value']}"}]
    return out

"""The smaller hospital registers. Each kind says who may open one, who may move it on, and its own rule.

Nothing here ranks, matches or decides for anyone: blood groups must be typed identically, ambulances are
listed in the order they were asked for, and a trial register holds no eligibility rules.
"""
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from ..models import Case

GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
THEATRES = ["Theatre 1", "Theatre 2"]
VEHICLES = ["Ambulance 1", "Ambulance 2"]
STAFF = {"doctor", "admin", "nurse", "receptionist", "lab_technician", "pharmacist", "billing_officer",
         "operations_manager"}


@dataclass(frozen=True)
class Field:
    name: str
    label: str
    type: str = "text"  # text | textarea | number | date | datetime-local | select
    options: tuple[str, ...] = ()


@dataclass(frozen=True)
class Kind:
    label: str
    group: str
    create: set[str]
    view: set[str]  # who sees every row; anyone else who may create sees only their own
    fields: tuple[Field, ...]
    start: str
    # (from, to) -> roles that may make the move
    moves: dict[tuple[str, str], set[str]] = field(default_factory=dict)
    patient: bool = False  # tied to one patient
    shows_patient: tuple[str, ...] = ()  # statuses the patient can see
    own_only: tuple[str, ...] = ()  # moves to these only by whoever opened the row


DOC, ADM, NUR = {"doctor"}, {"admin"}, {"nurse"}
KINDS: dict[str, Kind] = {
    "referral_followup": Kind(
        "Referral follow-up", "Patient care", DOC, {"receptionist"}, patient=True,
        fields=(Field("referred_to", "Referred to"), Field("note", "Note", "textarea")), start="open",
        moves={("open", "contacted"): {"receptionist"}, ("contacted", "closed"): {"receptionist", "doctor"},
               ("open", "closed"): DOC}, shows_patient=("open", "contacted", "closed")),
    "certificate": Kind(
        "Medical certificate", "Patient care", DOC, set(), patient=True,
        fields=(Field("title", "Title"), Field("body", "Certificate text", "textarea")), start="draft",
        moves={("draft", "issued"): DOC, ("issued", "revoked"): DOC}, shows_patient=("issued", "revoked"),
        own_only=("issued", "revoked")),
    "chronic_plan": Kind(
        "Long-term care plan", "Patient care", DOC, set(), patient=True,
        fields=(Field("condition", "Condition, as recorded by the doctor"), Field("plan", "Plan", "textarea"),
                Field("review_on", "Next review", "date")), start="active",
        moves={("active", "active"): DOC, ("active", "closed"): DOC}, shows_patient=("active", "closed")),
    "access_drill": Kind(
        "Emergency-access drill (grants no access)", "Patient care", DOC, ADM, patient=True,
        fields=(Field("reason", "Why access would be needed", "textarea"),), start="requested",
        moves={("requested", "reviewed"): ADM}),
    "theatre": Kind(
        "Operation theatre", "Theatre and blood", DOC, NUR | ADM, patient=True,
        fields=(Field("theatre", "Theatre", "select", tuple(THEATRES)), Field("procedure", "Procedure"),
                Field("starts_at", "Start", "datetime-local"), Field("minutes", "Minutes", "number")),
        start="booked",
        moves={("booked", "in_progress"): NUR, ("in_progress", "completed"): NUR,
               ("booked", "cancelled"): DOC | ADM},
        shows_patient=("booked", "in_progress", "completed", "cancelled")),
    "blood_unit": Kind(
        "Blood units", "Theatre and blood", {"lab_technician"}, {"lab_technician", "admin"},
        fields=(Field("unit_no", "Unit number"), Field("group", "Group", "select", tuple(GROUPS)),
                Field("expires_on", "Expires on", "date")), start="available",
        moves={("available", "discarded"): {"lab_technician"}}),
    "blood_request": Kind(
        "Blood requests", "Theatre and blood", DOC, {"lab_technician", "admin"}, patient=True,
        fields=(Field("group", "Group", "select", tuple(GROUPS)), Field("units", "Units", "number")),
        start="requested",
        moves={("requested", "issued"): {"lab_technician"}, ("requested", "cancelled"): DOC}),
    "ambulance": Kind(
        "Ambulance trips", "Operations", {"receptionist"}, {"receptionist", "admin", "operations_manager"},
        fields=(Field("vehicle", "Vehicle", "select", tuple(VEHICLES)), Field("pickup", "Pick-up place"),
                Field("caller", "Caller's contact")), start="requested",
        moves={("requested", "dispatched"): {"receptionist"}, ("dispatched", "completed"): {"receptionist"},
               ("requested", "cancelled"): {"receptionist"}}),
    "incident": Kind(
        "Incident reports", "Operations", STAFF, ADM,
        fields=(Field("place", "Where"), Field("description", "What happened", "textarea")), start="reported",
        moves={("reported", "under_review"): ADM, ("under_review", "closed"): ADM}),
    "equipment": Kind(
        "Equipment", "Operations", ADM, STAFF,
        fields=(Field("tag", "Asset tag"), Field("name", "Name"), Field("location", "Location")),
        start="in_service",
        moves={("in_service", "out_of_service"): NUR | ADM | {"lab_technician"},
               ("out_of_service", "in_service"): ADM, ("out_of_service", "retired"): ADM}),
    "procurement": Kind(
        "Purchase orders", "Operations", {"nurse", "lab_technician", "pharmacist"}, ADM,
        fields=(Field("item", "Item"), Field("quantity", "Quantity", "number"), Field("reason", "Reason")),
        start="requested",
        moves={("requested", "approved"): ADM, ("requested", "rejected"): ADM,
               ("approved", "received"): {"nurse", "lab_technician", "pharmacist"}},
        own_only=("received",)),
    "medicine_return": Kind(
        "Returned medicines", "Operations", {"pharmacist"}, {"pharmacist", "admin"},
        fields=(Field("medicine", "Medicine"), Field("quantity", "Quantity", "number"), Field("reason", "Reason")),
        start="received", moves={("received", "destroyed"): {"pharmacist"}}),
    "handover": Kind(
        "Nursing handover", "Patient care", NUR, NUR,
        fields=(Field("area", "Ward or area"), Field("note", "Handover note", "textarea")), start="open",
        moves={("open", "acknowledged"): NUR}),
    "trial": Kind(
        "Trial register", "Research", ADM, ADM | DOC,
        fields=(Field("title", "Study title"), Field("sponsor", "Sponsor"), Field("summary", "Summary", "textarea")),
        start="draft", moves={("draft", "open"): ADM, ("open", "closed"): ADM}),
}


def clean(kind: Kind, data: dict) -> dict:
    """Only the listed fields, each present and of its type."""
    out: dict = {}
    for f in kind.fields:
        value = str(data.get(f.name, "")).strip()
        if not value or len(value) > (2000 if f.type == "textarea" else 200):
            raise HTTPException(422, f"Fill in: {f.label}")
        try:
            if f.type == "number":
                out[f.name] = int(value)
                if not 1 <= out[f.name] <= 100000:
                    raise ValueError
                continue
            if f.type == "date":
                date.fromisoformat(value)
            if f.type == "datetime-local":
                datetime.fromisoformat(value)
        except ValueError:
            raise HTTPException(422, f"Check the value of: {f.label}")
        if f.type == "select" and value not in f.options:
            raise HTTPException(422, f"Choose one of the listed values for: {f.label}")
        out[f.name] = value
    return out


def lock(db: Session, name: str) -> None:
    """Held until the transaction ends, so two requests cannot both pass the same check."""
    db.execute(text("select pg_advisory_xact_lock(hashtext(:name))"), {"name": f"register:{name}"})


def rows(db: Session, kind: str, *statuses: str) -> list[Case]:
    return list(db.scalars(select(Case).where(Case.kind == kind, Case.status.in_(statuses)).order_by(Case.id)))


def check_new(db: Session, kind: str, data: dict, today: date) -> None:
    if kind == "theatre":
        if not 10 <= data["minutes"] <= 600:
            raise HTTPException(422, "A booking lasts 10 to 600 minutes")
        start = datetime.fromisoformat(data["starts_at"])
        end = start + timedelta(minutes=data["minutes"])
        for other in rows(db, kind, "booked", "in_progress"):
            begins = datetime.fromisoformat(other.data["starts_at"])
            if (other.data["theatre"] == data["theatre"] and start < begins + timedelta(minutes=other.data["minutes"])
                    and begins < end):
                raise HTTPException(409, "That theatre is already booked at that time")
    elif kind == "blood_unit":
        if any(r.data["unit_no"] == data["unit_no"] for r in rows(db, kind, "available", "issued", "discarded")):
            raise HTTPException(409, "That unit number is already recorded")
        if date.fromisoformat(data["expires_on"]) < today:
            raise HTTPException(422, "That unit has already expired")
    elif kind == "blood_request" and data["units"] > 4:
        raise HTTPException(422, "Request at most 4 units at a time")
    elif kind == "equipment" and any(r.data["tag"] == data["tag"]
                                     for r in rows(db, kind, "in_service", "out_of_service")):
        raise HTTPException(409, "That asset tag is in use")


def check_move(db: Session, case: Case, to: str, note: str, today: date) -> None:
    if case.kind == "ambulance" and to == "dispatched":
        if any(r.data["vehicle"] == case.data["vehicle"] for r in rows(db, case.kind, "dispatched")):
            raise HTTPException(409, "That ambulance is still out")
    elif case.kind == "blood_request" and to == "issued":
        units = [u for u in rows(db, "blood_unit", "available")
                 if u.data["group"] == case.data["group"] and date.fromisoformat(u.data["expires_on"]) >= today]
        units = sorted(units, key=lambda u: u.data["expires_on"])[:case.data["units"]]
        if len(units) < case.data["units"]:
            raise HTTPException(409, "Not enough unexpired units of exactly that group")
        for unit in units:
            unit.status = "issued"
        case.data = {**case.data, "issued_units": ", ".join(u.data["unit_no"] for u in units)}
    elif case.kind == "incident" and to == "closed" and not note.strip():
        raise HTTPException(422, "Write what was done before closing")

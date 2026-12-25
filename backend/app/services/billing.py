"""Bills built from what happened at a visit. Every price is invented and held here, never taken from
a request, and no money moves: "paid" only records that the desk says so."""
from collections import Counter

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import (
    Admission,
    Appointment,
    Consultation,
    Discharge,
    Dispensation,
    Invoice,
    InvoiceLine,
    LabOrder,
    Prescription,
)
from .appointments import tz
from .care import TESTS

# code -> (description, rupees per unit)
PRICES: dict[str, tuple[str, int]] = {
    "consultation": ("Consultation", 500), "registration": ("Registration", 100), "nursing": ("Nursing care", 200),
    "dressing": ("Dressing", 250), "medicine": ("Medicine, per unit", 3),
    **{f"lab:{code}": (name, price) for (code, (name, _)), price in zip(TESTS.items(), [350, 80, 400, 600, 450],
                                                                       strict=True)},
}


def events(db: Session, appointment: Appointment) -> list[InvoiceLine]:
    """One line for each billable thing on record for this visit."""
    out = []

    def line(source: str, code: str, quantity: int, description: str | None = None, price: int | None = None):
        name, unit = PRICES.get(code, (description, price))
        out.append(InvoiceLine(source=source, code=code, description=description or name, quantity=quantity,
                               unit_price=unit if price is None else price))

    consultation = db.scalars(select(Consultation).where(
        Consultation.appointment_id == appointment.id)).unique().one_or_none()
    if consultation:
        line(f"consultation:{consultation.id}", "consultation", 1)
    for order in db.scalars(select(LabOrder).where(LabOrder.appointment_id == appointment.id,
                                                   LabOrder.status == "verified").order_by(LabOrder.id)).unique():
        line(f"lab:{order.id}", f"lab:{order.test_code}", 1)
    if consultation:
        for d in db.scalars(select(Dispensation).join(Prescription, Prescription.id == Dispensation.prescription_id)
                            .where(Prescription.consultation_id == consultation.id)
                            .order_by(Dispensation.id)).unique():
            line(f"dispense:{d.id}", "medicine", d.quantity, f"{d.batch.medicine.name}, per {d.batch.medicine.unit}")
    stay = db.scalars(select(Admission).where(Admission.appointment_id == appointment.id,
                                              Admission.discharged_at.is_not(None))).unique().one_or_none()
    if stay:  # charged by the night, at the last ward's rate, with a minimum of one day
        days = (stay.discharged_at.astimezone(tz()).date() - stay.admitted_at.astimezone(tz()).date()).days
        line(f"bed:{stay.id}", "bed", max(1, days), f"{stay.bed.ward.name}, per day", stay.bed.ward.daily_rate)
    return out


def refresh(db: Session, invoice: Invoice) -> None:
    have = {line.source for line in invoice.lines}
    invoice.lines.extend(line for line in events(db, invoice.appointment) if line.source not in have)


def checklist(db: Session, invoice: Invoice) -> list[dict]:
    """Paperwork an insurer usually asks for. It says what is missing, never whether a claim will pass."""
    visit = invoice.appointment_id

    def exists(model, *where) -> bool:
        return db.scalar(select(model.id).where(model.appointment_id == visit, *where).limit(1)) is not None

    items = [("Consultation on record", exists(Consultation)), ("Bill issued", invoice.status != "draft"),
             ("All ordered tests verified", not exists(LabOrder, LabOrder.status.not_in(["verified", "cancelled"])))]
    if exists(Admission):
        items += [("Discharge summary signed", exists(Discharge)),
                  ("Patient discharged from the bed", not exists(Admission, Admission.discharged_at.is_(None)))]
    return [{"item": item, "done": done} for item, done in items]


def invoice_out(invoice: Invoice) -> dict:
    repeated = {code for code, n in Counter((x.code, x.description) for x in invoice.lines).items() if n > 1}
    appt = invoice.appointment
    return {"id": invoice.id, "appointment_id": appt.id, "status": invoice.status, "visit": appt.starts_at,
            "doctor": appt.doctor.user.full_name, "patient": appt.patient.user.full_name,
            "lines": [{"id": x.id, "description": x.description, "quantity": x.quantity, "unit_price": x.unit_price,
                       "amount": x.quantity * x.unit_price, "manual": x.source == "manual",
                       "duplicate": (x.code, x.description) in repeated} for x in invoice.lines],
            "total": sum(x.quantity * x.unit_price for x in invoice.lines)}


def patient_bills(db: Session, patient_id: int) -> list[dict]:
    rows = db.scalars(select(Invoice).join(Invoice.appointment)
                      .where(Appointment.patient_id == patient_id, Invoice.status != "draft")
                      .order_by(Invoice.id.desc())).unique()
    return [invoice_out(i) for i in rows]

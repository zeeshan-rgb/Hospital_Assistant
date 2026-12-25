"""Stock and dispensing. Nothing here chooses a medicine or a quantity: the pharmacist does, against a
doctor's prescription."""
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from .. import schemas, security
from ..db import get_db
from ..models import Appointment, Batch, Consultation, Dispensation, Medicine, Prescription, User
from ..services.appointments import notify
from ..services.visits import today_date
from .reception import number

router = APIRouter(prefix="/pharmacy", tags=["pharmacy"])
pharmacist = security.require("pharmacy.work")


def same_name(a: str, b: str) -> bool:
    return " ".join(a.lower().split()) == " ".join(b.lower().split())


@router.get("/stock")
def stock(user: User = Depends(pharmacist), db: Session = Depends(get_db)):
    today = today_date()
    rows = db.scalars(select(Batch).join(Batch.medicine).order_by(Medicine.name, Batch.expires_on)).unique()
    return [{"batch_id": b.id, "medicine": b.medicine.name, "unit": b.medicine.unit, "batch_no": b.batch_no,
             "expires_on": b.expires_on, "quantity": b.quantity, "expired": b.expires_on < today,
             "expiring": today <= b.expires_on <= today + timedelta(days=30)} for b in rows]


@router.post("/stock", status_code=201)
def receive(body: schemas.StockIn, request: Request, user: User = Depends(pharmacist), db: Session = Depends(get_db)):
    if body.expires_on < today_date():
        raise HTTPException(422, "Expired stock cannot be received")
    name = " ".join(body.medicine.split())
    medicine = next((m for m in db.scalars(select(Medicine)) if same_name(m.name, name)), None)
    if not medicine:
        medicine = Medicine(name=name, unit=body.unit)
        db.add(medicine)
        db.flush()
    batch = db.scalars(select(Batch).where(Batch.medicine_id == medicine.id, Batch.batch_no == body.batch_no)
                       .with_for_update(of=Batch)).unique().one_or_none()
    if batch and batch.expires_on != body.expires_on:
        raise HTTPException(409, "This batch is already recorded with a different expiry date")
    if batch:
        batch.quantity += body.quantity
    else:
        batch = Batch(medicine_id=medicine.id, batch_no=body.batch_no, expires_on=body.expires_on,
                      quantity=body.quantity)
        db.add(batch)
    db.flush()
    security.audit(db, user, "stock.received", "batch", batch.id, request)
    db.commit()
    return {"batch_id": batch.id}


@router.get("/prescriptions")
def to_dispense(request: Request, user: User = Depends(pharmacist), db: Session = Depends(get_db)):
    """Prescriptions still running and not yet marked complete."""
    finished = select(Dispensation.prescription_id).where(Dispensation.completes)
    rows = db.execute(
        select(Prescription, Appointment).join(Consultation, Consultation.id == Prescription.consultation_id)
        .join(Appointment, Appointment.id == Consultation.appointment_id)
        .where(Prescription.end_date >= today_date(), Prescription.id.not_in(finished))
        .order_by(Prescription.id)).unique().all()
    given: dict[int, list[str]] = {}
    for d in db.scalars(select(Dispensation).where(Dispensation.prescription_id.in_([p.id for p, _ in rows]))
                        .order_by(Dispensation.id)).unique():
        given.setdefault(d.prescription_id, []).append(f"{d.quantity} {d.batch.medicine.unit}, {d.batch.medicine.name}")
    security.audit(db, user, "prescriptions.viewed", request=request)
    db.commit()
    return [{"id": p.id, "patient": a.patient.user.full_name, "number": number(a.patient_id),
             "doctor": a.doctor.user.full_name, "medication": p.medication, "dosage": p.dosage,
             "instructions": p.instructions, "until": p.end_date, "given": given.get(p.id, [])} for p, a in rows]


@router.post("/dispense", status_code=201)
def dispense(body: schemas.DispenseIn, request: Request, user: User = Depends(pharmacist),
             db: Session = Depends(get_db)):
    # locked until commit, so two counters cannot both finish the same prescription
    if not db.scalar(select(Prescription.id).where(Prescription.id == body.prescription_id).with_for_update()):
        raise HTTPException(404, "Prescription not found")
    prescription = db.get(Prescription, body.prescription_id)
    if db.scalar(select(Dispensation.id).where(Dispensation.prescription_id == prescription.id,
                                               Dispensation.completes).limit(1)):
        raise HTTPException(409, "This prescription has already been dispensed in full")
    today = today_date()
    if prescription.end_date < today:
        raise HTTPException(409, "This prescription has ended")
    batch = db.get(Batch, body.batch_id)
    if not batch:
        raise HTTPException(404, "Batch not found")
    if batch.expires_on < today:
        raise HTTPException(409, "This batch has expired")
    differs = not same_name(batch.medicine.name, prescription.medication)
    if differs and not body.confirm_name_differs:
        raise HTTPException(409, f"The prescription says '{prescription.medication}' and this stock is "
                                 f"'{batch.medicine.name}'. Confirm that it is what was prescribed.")
    # takes the stock only if there is enough at this instant
    changed = db.execute(update(Batch).where(Batch.id == batch.id, Batch.quantity >= body.quantity)
                         .values(quantity=Batch.quantity - body.quantity))
    if not changed.rowcount:
        raise HTTPException(409, "There is not enough stock in this batch")
    row = Dispensation(prescription_id=prescription.id, batch_id=batch.id, quantity=body.quantity,
                       name_differed=differs, completes=body.completes, pharmacist_id=user.id)
    db.add(row)
    db.flush()
    appt = db.scalars(select(Appointment).join(Consultation, Consultation.appointment_id == Appointment.id)
                      .where(Consultation.id == prescription.consultation_id)).unique().one()
    notify(db, appt.patient.user_id, f"The pharmacy gave you: {batch.medicine.name}")
    security.audit(db, user, "medicine.dispensed", "dispensation", row.id, request)
    db.commit()
    return {"id": row.id}

"""The billing desk. It sees who, when and what was done, not clinical notes."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import schemas, security
from ..db import get_db
from ..models import Appointment, Consultation, Invoice, InvoiceLine, User
from ..services import billing
from ..services.appointments import notify
from .reception import number

router = APIRouter(prefix="/billing", tags=["billing"])
officer = security.require("billing.work")


def full(db: Session, invoice: Invoice) -> dict:
    return {**billing.invoice_out(invoice), "number": number(invoice.appointment.patient_id),
            "checklist": billing.checklist(db, invoice)}


def one(db: Session, invoice_id: int, draft_only: bool = False) -> Invoice:
    # locked until commit, so that a line cannot be added while the bill is being issued
    if not db.scalar(select(Invoice.id).where(Invoice.id == invoice_id).with_for_update()):
        raise HTTPException(404, "Bill not found")
    invoice = db.get(Invoice, invoice_id)
    if draft_only and invoice.status != "draft":
        raise HTTPException(409, "This bill has been issued and can no longer change")
    return invoice


@router.get("/visits")
def visits(request: Request, user: User = Depends(officer), db: Session = Depends(get_db)):
    """The last fifty visits with a consultation, with their bill if there is one."""
    rows = db.scalars(select(Appointment).join(Consultation, Consultation.appointment_id == Appointment.id)
                      .order_by(Consultation.id.desc()).limit(50)).unique().all()
    bills = {i.appointment_id: i for i in db.scalars(select(Invoice).where(
        Invoice.appointment_id.in_([a.id for a in rows]))).unique()}
    security.audit(db, user, "billing.viewed", request=request)
    db.commit()
    return [{"appointment_id": a.id, "patient": a.patient.user.full_name, "number": number(a.patient_id),
             "doctor": a.doctor.user.full_name, "visit": a.starts_at,
             "invoice_id": bills[a.id].id if a.id in bills else None,
             "status": bills[a.id].status if a.id in bills else None} for a in rows]


@router.get("/prices")
def prices(user: User = Depends(officer)):
    return [{"code": code, "description": name, "unit_price": price} for code, (name, price) in billing.PRICES.items()]


@router.post("/visits/{appointment_id}/invoice")
def build(appointment_id: int, request: Request, user: User = Depends(officer), db: Session = Depends(get_db)):
    """Creates the draft, or brings it up to date with anything recorded since."""
    appt = db.get(Appointment, appointment_id)
    if not appt or appt.status == "cancelled":
        raise HTTPException(404, "Visit not found")
    existing = db.scalar(select(Invoice.id).where(Invoice.appointment_id == appt.id))
    if existing:
        invoice = one(db, existing)
    else:
        invoice = Invoice(appointment_id=appt.id)
        db.add(invoice)
        try:
            db.flush()
        except IntegrityError:
            raise HTTPException(409, "The bill was just created. Please refresh.")
        db.refresh(invoice)
    if invoice.status == "draft":
        billing.refresh(db, invoice)
        security.audit(db, user, "invoice.built", "invoice", invoice.id, request)
    db.commit()
    return full(db, invoice)


@router.post("/invoices/{invoice_id}/lines", status_code=201)
def add_line(invoice_id: int, body: schemas.InvoiceLineIn, request: Request, user: User = Depends(officer),
             db: Session = Depends(get_db)):
    invoice = one(db, invoice_id, draft_only=True)
    if body.code not in billing.PRICES:
        raise HTTPException(422, "Unknown item")
    name, price = billing.PRICES[body.code]
    invoice.lines.append(InvoiceLine(source="manual", code=body.code, description=name, quantity=body.quantity,
                                     unit_price=price))
    security.audit(db, user, "invoice.line_added", "invoice", invoice.id, request)
    db.commit()
    return full(db, invoice)


@router.delete("/invoices/{invoice_id}/lines/{line_id}")
def remove_line(invoice_id: int, line_id: int, request: Request, user: User = Depends(officer),
                db: Session = Depends(get_db)):
    """Only a line added by hand can be taken off; what happened at the visit stays on the bill."""
    invoice = one(db, invoice_id, draft_only=True)
    line = next((x for x in invoice.lines if x.id == line_id), None)
    if not line:
        raise HTTPException(404, "Line not found")
    if line.source != "manual":
        raise HTTPException(409, "This line comes from the visit record and cannot be removed")
    invoice.lines.remove(line)
    security.audit(db, user, "invoice.line_removed", "invoice", invoice.id, request)
    db.commit()
    return full(db, invoice)


@router.post("/invoices/{invoice_id}/issue")
def issue(invoice_id: int, request: Request, user: User = Depends(officer), db: Session = Depends(get_db)):
    invoice = one(db, invoice_id, draft_only=True)
    if not invoice.lines:
        raise HTTPException(409, "There is nothing to bill")
    invoice.status, invoice.issued_at = "issued", datetime.now(timezone.utc)
    notify(db, invoice.appointment.patient.user_id, "Your hospital bill is ready")
    security.audit(db, user, "invoice.issued", "invoice", invoice.id, request)
    db.commit()
    return full(db, invoice)


@router.post("/invoices/{invoice_id}/paid")
def paid(invoice_id: int, request: Request, user: User = Depends(officer), db: Session = Depends(get_db)):
    invoice = one(db, invoice_id)
    if invoice.status != "issued":
        raise HTTPException(409, "Only an issued bill can be marked as paid")
    invoice.status, invoice.paid_at = "paid", datetime.now(timezone.utc)
    security.audit(db, user, "invoice.paid", "invoice", invoice.id, request)
    db.commit()
    return full(db, invoice)

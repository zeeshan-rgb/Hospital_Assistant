"""The test catalogue, and what is shown of orders, referrals and discharge summaries.

One rule matters here: a result leaves the laboratory only once it is verified. Reference ranges are
invented demonstration values, printed beside a result; nothing marks a result as normal or abnormal.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Admission, Appointment, Consultation, Discharge, Dispensation, LabOrder, Prescription, Referral

# code -> (name, [(measure, unit, reference range)])
TESTS: dict[str, tuple[str, list[tuple[str, str, str]]]] = {
    "cbc": ("Complete blood count", [
        ("Haemoglobin", "g/dL", "12.0 - 17.0"), ("Total WBC count", "cells/cumm", "4000 - 11000"),
        ("Platelet count", "/cumm", "150000 - 410000")]),
    "glucose": ("Fasting glucose", [("Fasting glucose", "mg/dL", "70 - 100")]),
    "hba1c": ("HbA1c", [("HbA1c", "%", "< 5.7")]),
    "lipid": ("Lipid profile", [("Total cholesterol", "mg/dL", "< 200"), ("HDL cholesterol", "mg/dL", "> 40"),
                                ("LDL cholesterol", "mg/dL", "< 130"), ("Triglycerides", "mg/dL", "< 150")]),
    "renal": ("Kidney function", [("Serum creatinine", "mg/dL", "0.6 - 1.3"), ("Blood urea", "mg/dL", "15 - 40")]),
}


def order_out(o: LabOrder) -> dict:
    verified = o.status == "verified"
    return {"id": o.id, "appointment_id": o.appointment_id, "test": TESTS[o.test_code][0], "note": o.note,
            "status": o.status, "ordered_at": o.ordered_at, "doctor": o.appointment.doctor.user.full_name,
            "results": o.results if verified else [], "comment": o.comment if verified else "",
            "verified_at": o.verified_at}


def orders(db: Session, patient_id: int, doctor_id: int | None = None) -> list[dict]:
    query = select(LabOrder).join(LabOrder.appointment).where(Appointment.patient_id == patient_id)
    if doctor_id:
        query = query.where(Appointment.doctor_id == doctor_id)
    return [order_out(o) for o in db.scalars(query.order_by(LabOrder.id.desc())).unique()]


def referrals(db: Session, patient_id: int, doctor_id: int | None = None) -> list[dict]:
    query = select(Referral).join(Referral.appointment).where(Appointment.patient_id == patient_id)
    if doctor_id:
        query = query.where(Appointment.doctor_id == doctor_id)
    return [{"id": r.id, "department": r.department.name, "reason": r.reason, "created_at": r.created_at,
             "doctor": r.appointment.doctor.user.full_name}
            for r in db.scalars(query.order_by(Referral.id.desc())).unique()]


def discharges(db: Session, patient_id: int, appointment_id: int | None = None) -> list[dict]:
    query = select(Discharge).join(Discharge.appointment).where(Appointment.patient_id == patient_id)
    if appointment_id:
        query = query.where(Discharge.appointment_id == appointment_id)
    return [{"id": d.id, "summary": d.summary, "advice": d.advice, "created_at": d.created_at,
             "doctor": d.appointment.doctor.user.full_name}
            for d in db.scalars(query.order_by(Discharge.id.desc())).unique()]


def dispensed(db: Session, patient_id: int) -> list[dict]:
    rows = db.execute(select(Dispensation, Prescription.medication)
                      .join(Prescription, Prescription.id == Dispensation.prescription_id)
                      .where(Dispensation.prescription_id.in_(prescriptions_of(patient_id)))
                      .order_by(Dispensation.id.desc()))
    return [{"id": d.id, "medication": medication, "given": d.batch.medicine.name, "quantity": d.quantity,
             "unit": d.batch.medicine.unit, "at": d.at} for d, medication in rows]


def prescriptions_of(patient_id: int):
    return (select(Prescription.id).join(Consultation, Consultation.id == Prescription.consultation_id)
            .join(Appointment, Appointment.id == Consultation.appointment_id)
            .where(Appointment.patient_id == patient_id))


def admission_out(a: Admission) -> dict:
    return {"id": a.id, "ward": a.bed.ward.name, "bed": a.bed.label, "admitted_at": a.admitted_at,
            "discharged_at": a.discharged_at}


def admission(db: Session, appointment_id: int) -> dict | None:
    row = db.scalars(select(Admission).where(Admission.appointment_id == appointment_id)).unique().one_or_none()
    return admission_out(row) if row else None


def admissions_of(db: Session, patient_id: int) -> list[dict]:
    return [admission_out(a) for a in db.scalars(
        select(Admission).where(Admission.patient_id == patient_id).order_by(Admission.id.desc())).unique()]


def summary(db: Session, patient_id: int) -> dict:
    return {"orders": [o for o in orders(db, patient_id) if o["status"] != "cancelled"],
            "referrals": referrals(db, patient_id), "discharges": discharges(db, patient_id),
            "dispensed": dispensed(db, patient_id)}

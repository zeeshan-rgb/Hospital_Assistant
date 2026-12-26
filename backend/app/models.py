from datetime import date, datetime, time, timezone

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    JSON,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    Time,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base
from .permissions import ROLES

EMBEDDING_DIM = 384


def now() -> datetime:
    return datetime.now(timezone.utc)


def fk(target: str, **kw):
    return mapped_column(ForeignKey(target, ondelete=kw.pop("ondelete", "CASCADE")), index=True, **kw)


def stamp():
    return mapped_column(DateTime(timezone=True), default=now)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint(f"role in ({', '.join(map(repr, ROLES))})", name="ck_user_role"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    full_name: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(20))
    is_active: Mapped[bool] = mapped_column(default=True)
    token_version: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = stamp()


class Patient(Base):
    __tablename__ = "patients"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    date_of_birth: Mapped[date | None] = mapped_column(Date)
    gender: Mapped[str | None] = mapped_column(String(20))
    phone: Mapped[str | None] = mapped_column(String(20))
    preferred_language: Mapped[str] = mapped_column(String(2), default="en")
    user: Mapped[User] = relationship(lazy="joined")


class Department(Base):
    __tablename__ = "departments"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    description: Mapped[str] = mapped_column(String(300), default="")


class Doctor(Base):
    __tablename__ = "doctors"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    department_id: Mapped[int | None] = fk("departments.id", ondelete="SET NULL", nullable=True)
    specialization: Mapped[str] = mapped_column(String(120), default="")
    registration_no: Mapped[str] = mapped_column(String(60), default="")
    bio: Mapped[str] = mapped_column(String(600), default="")
    is_approved: Mapped[bool] = mapped_column(default=False)
    user: Mapped[User] = relationship(lazy="joined")
    department: Mapped[Department | None] = relationship(lazy="joined")


class Availability(Base):
    __tablename__ = "availability"
    __table_args__ = (
        CheckConstraint("weekday between 0 and 6", name="ck_weekday"),
        CheckConstraint("end_time > start_time", name="ck_window"),
        CheckConstraint("slot_minutes between 5 and 120", name="ck_slot"),
        UniqueConstraint("doctor_id", "weekday", "start_time"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    doctor_id: Mapped[int] = fk("doctors.id")
    weekday: Mapped[int]  # Monday = 0
    start_time: Mapped[time] = mapped_column(Time)
    end_time: Mapped[time] = mapped_column(Time)
    slot_minutes: Mapped[int] = mapped_column(default=20)


class Appointment(Base):
    """Overlaps are rejected by PostgreSQL exclusion constraints (see the initial migration)."""
    __tablename__ = "appointments"
    __table_args__ = (
        CheckConstraint("status in ('booked','completed','cancelled')", name="ck_appt_status"),
        CheckConstraint("ends_at > starts_at", name="ck_appt_times"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = fk("patients.id")
    doctor_id: Mapped[int] = fk("doctors.id")
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(10), default="booked")
    reason: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = stamp()
    reminded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    patient: Mapped[Patient] = relationship(lazy="joined")
    doctor: Mapped[Doctor] = relationship(lazy="joined")


class Consultation(Base):
    __tablename__ = "consultations"
    id: Mapped[int] = mapped_column(primary_key=True)
    appointment_id: Mapped[int] = mapped_column(ForeignKey("appointments.id", ondelete="CASCADE"), unique=True)
    notes: Mapped[str] = mapped_column(Text)  # doctor-only
    patient_summary: Mapped[str] = mapped_column(Text, default="")
    follow_up_on: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = stamp()
    appointment: Mapped[Appointment] = relationship(lazy="joined")
    prescriptions: Mapped[list["Prescription"]] = relationship(lazy="selectin")


class ConsultationDraft(Base):
    """A doctor's unsigned working note. It is not part of the record until approved."""
    __tablename__ = "consultation_drafts"
    __table_args__ = (CheckConstraint("origin in ('template','ai','doctor')", name="ck_draft_origin"),
                      CheckConstraint("status in ('draft','approved')", name="ck_draft_status"))
    id: Mapped[int] = mapped_column(primary_key=True)
    appointment_id: Mapped[int] = mapped_column(ForeignKey("appointments.id", ondelete="CASCADE"), unique=True)
    notes: Mapped[str] = mapped_column(Text)
    patient_summary: Mapped[str] = mapped_column(Text, default="")
    origin: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(10), default="draft")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class Prescription(Base):
    __tablename__ = "prescriptions"
    id: Mapped[int] = mapped_column(primary_key=True)
    consultation_id: Mapped[int] = fk("consultations.id")
    medication: Mapped[str] = mapped_column(String(160))
    dosage: Mapped[str] = mapped_column(String(80))
    instructions: Mapped[str] = mapped_column(String(300), default="")
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    reminders: Mapped[list["MedicationReminder"]] = relationship(lazy="selectin")


class MedicationReminder(Base):
    __tablename__ = "medication_reminders"
    id: Mapped[int] = mapped_column(primary_key=True)
    prescription_id: Mapped[int] = fk("prescriptions.id")
    patient_id: Mapped[int] = fk("patients.id")
    time_of_day: Mapped[time] = mapped_column(Time)
    active: Mapped[bool] = mapped_column(default=True)


class MedicalRecord(Base):
    __tablename__ = "medical_records"
    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = fk("patients.id")
    title: Mapped[str] = mapped_column(String(200))
    stored_name: Mapped[str] = mapped_column(String(80), unique=True)
    size_bytes: Mapped[int]
    page_count: Mapped[int]
    status: Mapped[str] = mapped_column(String(20))  # extracted | partial | needs_ocr
    extracted: Mapped[dict] = mapped_column(JSON, default=dict)
    uploaded_at: Mapped[datetime] = stamp()


class Consent(Base):
    __tablename__ = "consents"
    __table_args__ = (CheckConstraint("purpose in ('records','handover','ai','scribe')", name="ck_consent_purpose"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = fk("patients.id")
    doctor_id: Mapped[int] = fk("doctors.id")
    purpose: Mapped[str] = mapped_column(String(10))
    granted_at: Mapped[datetime] = stamp()
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AISession(Base):
    __tablename__ = "ai_sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = fk("patients.id")
    title: Mapped[str] = mapped_column(String(120), default="New conversation")
    created_at: Mapped[datetime] = stamp()


class AIMessage(Base):
    __tablename__ = "ai_messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = fk("ai_sessions.id")
    role: Mapped[str] = mapped_column(String(10))
    content: Mapped[str] = mapped_column(Text)
    meta: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = stamp()


class Handover(Base):
    """A summary the patient has reviewed and chosen to send to one doctor."""
    __tablename__ = "handovers"
    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = fk("patients.id")
    doctor_id: Mapped[int] = fk("doctors.id")
    summary: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = stamp()


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"
    __table_args__ = (UniqueConstraint("title", "version"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    publisher: Mapped[str] = mapped_column(String(200))
    source_url: Mapped[str] = mapped_column(String(500), default="")
    published_on: Mapped[str] = mapped_column(String(20), default="")
    version: Mapped[str] = mapped_column(String(20), default="1")
    chunks: Mapped[list["KnowledgeChunk"]] = relationship(cascade="all, delete-orphan")


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"
    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = fk("knowledge_documents.id")
    page: Mapped[int]
    ordinal: Mapped[int]
    content: Mapped[str] = mapped_column(Text)
    embedding = mapped_column(Vector(EMBEDDING_DIM))  # by words
    semantic = mapped_column(Vector(EMBEDDING_DIM))  # by meaning, if the model is there
    document: Mapped[KnowledgeDocument] = relationship(lazy="joined", overlaps="chunks")


class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = fk("users.id")
    message: Mapped[str] = mapped_column(String(300))
    is_read: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = stamp()


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int | None] = fk("users.id", ondelete="SET NULL", nullable=True)
    action: Mapped[str] = mapped_column(String(60))
    entity: Mapped[str] = mapped_column(String(40), default="")
    entity_id: Mapped[int | None]
    ip: Mapped[str] = mapped_column(String(45), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


Index("ix_consent_lookup", Consent.patient_id, Consent.doctor_id, Consent.purpose)


class Visit(Base):
    """One arrival at the hospital. Every visit belongs to an appointment; a walk-in gets one on arrival."""
    __tablename__ = "visits"
    __table_args__ = (
        CheckConstraint("stage in ('checked_in','intake','waiting','consultation','done','left')",
                        name="ck_visit_stage"),
        UniqueConstraint("day", "department_id", "token", name="uq_visit_token"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    appointment_id: Mapped[int] = mapped_column(ForeignKey("appointments.id", ondelete="CASCADE"), unique=True)
    department_id: Mapped[int] = fk("departments.id")
    day: Mapped[date] = mapped_column(Date)
    token: Mapped[int]
    stage: Mapped[str] = mapped_column(String(20))
    checked_in_at: Mapped[datetime] = stamp()
    appointment: Mapped[Appointment] = relationship(lazy="joined")
    department: Mapped[Department] = relationship(lazy="joined")


class VisitEvent(Base):
    """Who moved a visit, and when. Rows are only ever added."""
    __tablename__ = "visit_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    visit_id: Mapped[int] = fk("visits.id")
    from_stage: Mapped[str] = mapped_column(String(20))
    to_stage: Mapped[str] = mapped_column(String(20))
    actor_id: Mapped[int | None] = fk("users.id", ondelete="SET NULL", nullable=True)
    at: Mapped[datetime] = stamp()


class Observation(Base):
    """What a nurse recorded. A correction is a new row that points at the one it replaces."""
    __tablename__ = "observations"
    id: Mapped[int] = mapped_column(primary_key=True)
    visit_id: Mapped[int] = fk("visits.id")
    author_id: Mapped[int | None] = fk("users.id", ondelete="SET NULL", nullable=True)
    replaces_id: Mapped[int | None] = mapped_column(ForeignKey("observations.id", ondelete="CASCADE"), unique=True)
    systolic: Mapped[int | None]
    diastolic: Mapped[int | None]
    pulse: Mapped[int | None]
    temperature_c: Mapped[float | None]
    spo2: Mapped[int | None]
    weight_kg: Mapped[float | None]
    height_cm: Mapped[float | None]
    note: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = stamp()
    author: Mapped[User | None] = relationship(lazy="joined")


class LabOrder(Base):
    """A test a doctor asked for, from the order to the verified result."""
    __tablename__ = "lab_orders"
    __table_args__ = (CheckConstraint("status in ('ordered','collected','entered','verified','cancelled')",
                                      name="ck_lab_status"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    appointment_id: Mapped[int] = fk("appointments.id")
    test_code: Mapped[str] = mapped_column(String(30))
    note: Mapped[str] = mapped_column(String(300), default="")  # the doctor's question to the laboratory
    status: Mapped[str] = mapped_column(String(10), default="ordered")
    sample_code: Mapped[str | None] = mapped_column(String(20), unique=True)
    results: Mapped[list] = mapped_column(JSON, default=list)
    comment: Mapped[str] = mapped_column(String(500), default="")
    ordered_at: Mapped[datetime] = stamp()
    collected_by: Mapped[int | None] = fk("users.id", ondelete="SET NULL", nullable=True)
    collected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    entered_by: Mapped[int | None] = fk("users.id", ondelete="SET NULL", nullable=True)
    entered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verified_by: Mapped[int | None] = fk("users.id", ondelete="SET NULL", nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    appointment: Mapped[Appointment] = relationship(lazy="joined")


class Referral(Base):
    __tablename__ = "referrals"
    id: Mapped[int] = mapped_column(primary_key=True)
    appointment_id: Mapped[int] = fk("appointments.id")
    department_id: Mapped[int] = fk("departments.id")
    reason: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = stamp()
    appointment: Mapped[Appointment] = relationship(lazy="joined")
    department: Mapped[Department] = relationship(lazy="joined")


class Discharge(Base):
    """A doctor's signed summary for the patient. It is written once and not edited."""
    __tablename__ = "discharges"
    id: Mapped[int] = mapped_column(primary_key=True)
    appointment_id: Mapped[int] = mapped_column(ForeignKey("appointments.id", ondelete="CASCADE"), unique=True)
    summary: Mapped[str] = mapped_column(Text)
    advice: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = stamp()
    appointment: Mapped[Appointment] = relationship(lazy="joined")


class Medicine(Base):
    __tablename__ = "medicines"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), unique=True)
    unit: Mapped[str] = mapped_column(String(20))


class Batch(Base):
    __tablename__ = "batches"
    __table_args__ = (CheckConstraint("quantity >= 0", name="ck_batch_quantity"),
                      UniqueConstraint("medicine_id", "batch_no"))
    id: Mapped[int] = mapped_column(primary_key=True)
    medicine_id: Mapped[int] = fk("medicines.id")
    batch_no: Mapped[str] = mapped_column(String(40))
    expires_on: Mapped[date] = mapped_column(Date)  # usable up to and including this day
    quantity: Mapped[int]
    medicine: Mapped[Medicine] = relationship(lazy="joined")


class Dispensation(Base):
    __tablename__ = "dispensations"
    __table_args__ = (CheckConstraint("quantity > 0", name="ck_dispensed_quantity"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    prescription_id: Mapped[int] = fk("prescriptions.id")
    batch_id: Mapped[int] = fk("batches.id", ondelete="RESTRICT")
    quantity: Mapped[int]
    name_differed: Mapped[bool]  # the pharmacist confirmed stock named differently from the prescription
    completes: Mapped[bool]  # nothing more is to be given against this prescription
    pharmacist_id: Mapped[int | None] = fk("users.id", ondelete="SET NULL", nullable=True)
    at: Mapped[datetime] = stamp()
    batch: Mapped[Batch] = relationship(lazy="joined")


class Ward(Base):
    __tablename__ = "wards"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    daily_rate: Mapped[int]  # whole rupees, invented


class Bed(Base):
    __tablename__ = "beds"
    id: Mapped[int] = mapped_column(primary_key=True)
    ward_id: Mapped[int] = fk("wards.id")
    label: Mapped[str] = mapped_column(String(20), unique=True)
    ward: Mapped[Ward] = relationship(lazy="joined")


class Admission(Base):
    """An open admission holds a bed. The database itself refuses a second occupant or a second bed."""
    __tablename__ = "admissions"
    __table_args__ = (
        Index("uq_bed_occupied", "bed_id", unique=True, postgresql_where=text("discharged_at is null")),
        Index("uq_patient_admitted", "patient_id", unique=True, postgresql_where=text("discharged_at is null")),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    appointment_id: Mapped[int] = mapped_column(ForeignKey("appointments.id", ondelete="CASCADE"), unique=True)
    patient_id: Mapped[int] = fk("patients.id")
    bed_id: Mapped[int] = fk("beds.id", ondelete="RESTRICT")
    admitted_at: Mapped[datetime] = stamp()
    discharged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    appointment: Mapped[Appointment] = relationship(lazy="joined")
    bed: Mapped[Bed] = relationship(lazy="joined")


class Invoice(Base):
    __tablename__ = "invoices"
    __table_args__ = (CheckConstraint("status in ('draft','issued','paid')", name="ck_invoice_status"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    appointment_id: Mapped[int] = mapped_column(ForeignKey("appointments.id", ondelete="CASCADE"), unique=True)
    status: Mapped[str] = mapped_column(String(10), default="draft")
    created_at: Mapped[datetime] = stamp()
    issued_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    appointment: Mapped[Appointment] = relationship(lazy="joined")
    lines: Mapped[list["InvoiceLine"]] = relationship(lazy="selectin", order_by="InvoiceLine.id",
                                                      cascade="all, delete-orphan")


class InvoiceLine(Base):
    __tablename__ = "invoice_lines"
    __table_args__ = (CheckConstraint("quantity > 0 and unit_price >= 0", name="ck_line_amounts"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    invoice_id: Mapped[int] = fk("invoices.id")
    source: Mapped[str] = mapped_column(String(40))  # the event it came from, or "manual"
    code: Mapped[str] = mapped_column(String(40))
    description: Mapped[str] = mapped_column(String(200))
    quantity: Mapped[int]
    unit_price: Mapped[int]


class CareGrant(Base):
    """What a patient lets one family member or carer see, and until when."""
    __tablename__ = "care_grants"
    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = fk("patients.id")
    caregiver_id: Mapped[int] = fk("users.id")
    scopes: Mapped[list] = mapped_column(JSON)
    created_at: Mapped[datetime] = stamp()
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class TwinRun(Base):
    """A saved experiment on the simulated hospital, with everything needed to repeat it."""
    __tablename__ = "twin_runs"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    assumptions: Mapped[dict] = mapped_column(JSON)
    results: Mapped[dict] = mapped_column(JSON)
    engine: Mapped[str] = mapped_column(String(20))
    created_by: Mapped[int | None] = fk("users.id", ondelete="SET NULL", nullable=True)
    created_at: Mapped[datetime] = stamp()


class AgentRun(Base):
    """One run of one agent. No question, answer or record text."""
    __tablename__ = "agent_runs"
    id: Mapped[int] = mapped_column(primary_key=True)
    agent: Mapped[str] = mapped_column(String(20))
    tool: Mapped[str | None] = mapped_column(String(30))
    outcome: Mapped[str] = mapped_column(String(20))
    latency_ms: Mapped[int] = mapped_column(default=0)
    model: Mapped[str] = mapped_column(String(80), default="")
    prompt_version: Mapped[str] = mapped_column(String(12), default="")
    prompt_tokens: Mapped[int] = mapped_column(default=0)
    completion_tokens: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


class Case(Base):
    """One row in one of the smaller registers (see services/registers.py)."""
    __tablename__ = "cases"
    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(30), index=True)
    status: Mapped[str] = mapped_column(String(20))
    patient_id: Mapped[int | None] = fk("patients.id", nullable=True)
    created_by: Mapped[int | None] = fk("users.id", ondelete="SET NULL", nullable=True)
    data: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = stamp()


class CaseEvent(Base):
    __tablename__ = "case_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    case_id: Mapped[int] = fk("cases.id")
    actor_id: Mapped[int | None] = fk("users.id", ondelete="SET NULL", nullable=True)
    status: Mapped[str] = mapped_column(String(20))
    note: Mapped[str] = mapped_column(String(500), default="")
    at: Mapped[datetime] = stamp()


class ScribeNote(Base):
    """A transcript and the note proposed from it. Not part of the record."""
    __tablename__ = "scribe_notes"
    __table_args__ = (CheckConstraint("status in ('draft','approved')", name="ck_scribe_status"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    appointment_id: Mapped[int] = mapped_column(ForeignKey("appointments.id", ondelete="CASCADE"), unique=True)
    transcript: Mapped[str] = mapped_column(Text)
    notes: Mapped[str] = mapped_column(Text)
    patient_summary: Mapped[str] = mapped_column(Text, default="")
    origin: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(10), default="draft")
    created_at: Mapped[datetime] = stamp()


class LibrarySource(Base):
    __tablename__ = "library_sources"
    __table_args__ = (CheckConstraint("status in ('pending','approved','withdrawn')", name="ck_source_status"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    publisher: Mapped[str] = mapped_column(String(200))
    url: Mapped[str] = mapped_column(String(500), default="")
    licence: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(10), default="pending")
    chunks: Mapped[list] = mapped_column(JSON)
    added_by: Mapped[int | None] = fk("users.id", ondelete="SET NULL", nullable=True)
    created_at: Mapped[datetime] = stamp()


class MonitorSession(Base):
    """A simulated monitor at a bed. One of each kind at a time."""
    __tablename__ = "monitor_sessions"
    __table_args__ = (Index("uq_monitor_open", "admission_id", "device", unique=True,
                            postgresql_where=text("stopped_at is null")),)
    id: Mapped[int] = mapped_column(primary_key=True)
    admission_id: Mapped[int] = fk("admissions.id")
    device: Mapped[str] = mapped_column(String(20))
    seed: Mapped[int]
    started_at: Mapped[datetime] = stamp()
    stopped_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class CallSignal(Base):
    """Connection details passed between two browsers in a video visit. No sound or picture."""
    __tablename__ = "call_signals"
    id: Mapped[int] = mapped_column(primary_key=True)
    appointment_id: Mapped[int] = fk("appointments.id")
    sender: Mapped[str] = mapped_column(String(10))
    kind: Mapped[str] = mapped_column(String(10))
    payload: Mapped[str] = mapped_column(Text, default="")
    at: Mapped[datetime] = stamp()

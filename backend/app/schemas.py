from datetime import date, datetime, time, timedelta
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

Language = Literal["en", "hi", "te"]
Password = Field(min_length=10, max_length=128)


class Register(BaseModel):
    email: EmailStr
    password: str = Password
    full_name: str = Field(min_length=2, max_length=120)
    role: Literal["patient", "doctor"] = "patient"
    accept_privacy: bool
    specialization: str = Field("", max_length=120)
    registration_no: str = Field("", max_length=60)


class StaffIn(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    role: Literal["nurse", "receptionist", "lab_technician", "pharmacist", "billing_officer",
                  "operations_manager", "caregiver"]


class Login(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


class PasswordChange(BaseModel):
    current_password: str = Field(max_length=128)
    password: str = Password


class PasswordReset(BaseModel):
    code: str = Field(max_length=600)
    password: str = Password


class PatientProfile(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    date_of_birth: date | None = None
    gender: str | None = Field(None, max_length=20)
    phone: str | None = Field(None, max_length=20, pattern=r"^\+?[0-9 \-]{7,20}$")
    preferred_language: Language = "en"

    @field_validator("date_of_birth")
    @classmethod
    def plausible_birth(cls, value: date | None) -> date | None:
        # One day of slack: the server clock may still be on yesterday when the hospital is not.
        if value and not date(1900, 1, 1) <= value <= date.today() + timedelta(days=1):
            raise ValueError("Enter a date of birth between 1900 and today")
        return value


class DoctorProfile(BaseModel):
    specialization: str = Field(max_length=120)
    bio: str = Field("", max_length=600)
    department_id: int | None = None


class Window(BaseModel):
    weekday: int = Field(ge=0, le=6)
    start_time: time
    end_time: time
    slot_minutes: int = Field(20, ge=5, le=120)

    @model_validator(mode="after")
    def ordered(self):
        if self.end_time <= self.start_time:
            raise ValueError("End time must be after start time")
        return self


class Book(BaseModel):
    doctor_id: int
    starts_at: datetime
    reason: str = Field("", max_length=500)
    confirm: Literal[True]  # booking is always an explicit user action


class Reschedule(BaseModel):
    starts_at: datetime
    confirm: Literal[True]


class PrescriptionIn(BaseModel):
    medication: str = Field(min_length=1, max_length=160)
    dosage: str = Field(min_length=1, max_length=80)
    instructions: str = Field("", max_length=300)
    start_date: date
    end_date: date
    times: list[time] = Field(default_factory=list, max_length=8)

    @model_validator(mode="after")
    def ordered(self):
        if self.end_date < self.start_date:
            raise ValueError("End date is before start date")
        return self


class ConsultationIn(BaseModel):
    notes: str = Field(min_length=1, max_length=5000)
    patient_summary: str = Field("", max_length=2000)
    prescriptions: list[PrescriptionIn] = Field(default_factory=list, max_length=20)
    follow_up_on: date | None = None
    reviewed: bool = False  # required when the note started as an AI draft


class DraftRequest(BaseModel):
    use_ai: bool = False


class DraftIn(BaseModel):
    notes: str = Field(min_length=1, max_length=5000)
    patient_summary: str = Field("", max_length=2000)


class ConsentIn(BaseModel):
    doctor_id: int
    purpose: Literal["records", "handover", "ai", "scribe"]


class HandoverIn(BaseModel):
    doctor_id: int
    summary: str = Field(min_length=5, max_length=3000)


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    language: Language = "en"


class FeedbackIn(BaseModel):
    rating: Literal["up", "down", "none"]


class SymptomIn(BaseModel):
    description: str = Field(min_length=3, max_length=1000)
    duration_days: int = Field(ge=0, le=3650)
    severity: Literal["mild", "moderate", "severe"]
    language: Language = "en"


class ReviewIn(BaseModel):
    status: Literal["confirmed", "corrected", "clear"]
    value: str = Field("", max_length=40)

    @model_validator(mode="after")
    def has_value(self):
        if self.status == "corrected" and not self.value.strip():
            raise ValueError("Enter the value printed on the report")
        return self


class Scenario(BaseModel):
    doctors: int = Field(ge=1, le=20)
    session_hours: int = Field(ge=1, le=12)
    slot_minutes: int = Field(ge=5, le=60)
    consult_minutes: int = Field(ge=3, le=90)
    no_show_rate: float = Field(ge=0, le=0.6)
    walk_ins_per_hour: float = Field(ge=0, le=30)
    arrival_spread_minutes: float = Field(ge=0, le=30)


class SimulationIn(BaseModel):
    scenarios: list[Scenario] = Field(min_length=1, max_length=2)
    runs: int = Field(100, ge=10, le=200)
    seed: int = Field(1, ge=0, le=1_000_000)


class DepartmentIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    description: str = Field("", max_length=300)


class ActiveIn(BaseModel):
    is_active: bool


class RegisterPatient(BaseModel):
    """Front-desk registration. Email is optional: not everyone who walks in has one."""
    full_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(max_length=20, pattern=r"^\+?[0-9 \-]{7,20}$")
    date_of_birth: date | None = None
    gender: str | None = Field(None, max_length=20)
    email: EmailStr | None = None
    confirm_new: bool = False  # set after the desk has looked at possible duplicates

    @field_validator("date_of_birth")
    @classmethod
    def plausible_birth(cls, value: date | None) -> date | None:
        return PatientProfile.plausible_birth(value)


class CheckIn(BaseModel):
    appointment_id: int | None = None
    code: str | None = Field(None, max_length=40)

    @model_validator(mode="after")
    def one_of(self):
        if (self.appointment_id is None) == (self.code is None):
            raise ValueError("Give an appointment or a check-in code")
        return self


class WalkIn(BaseModel):
    patient_id: int
    doctor_id: int


class ObservationIn(BaseModel):
    """The limits only catch typing mistakes. They say nothing about what is normal."""
    systolic: int | None = Field(None, ge=40, le=300)
    diastolic: int | None = Field(None, ge=20, le=200)
    pulse: int | None = Field(None, ge=20, le=300)
    temperature_c: float | None = Field(None, ge=30, le=45)
    spo2: int | None = Field(None, ge=40, le=100)
    weight_kg: float | None = Field(None, ge=0.5, le=400)
    height_cm: float | None = Field(None, ge=30, le=250)
    note: str = Field("", max_length=500)
    replaces_id: int | None = None

    @model_validator(mode="after")
    def something(self):
        if not self.note.strip() and all(v is None for k, v in self if k not in ("note", "replaces_id")):
            raise ValueError("Record at least one measurement or a note")
        return self


class LabOrderIn(BaseModel):
    test_code: str = Field(max_length=30)
    note: str = Field("", max_length=300)


class ReferralIn(BaseModel):
    department_id: int
    reason: str = Field(min_length=3, max_length=500)


class DischargeIn(BaseModel):
    summary: str = Field(min_length=3, max_length=3000)
    advice: str = Field("", max_length=2000)


class ResultIn(BaseModel):
    values: dict[str, str] = Field(max_length=30)
    comment: str = Field("", max_length=500)


class StockIn(BaseModel):
    medicine: str = Field(min_length=2, max_length=160)
    unit: str = Field(min_length=1, max_length=20)
    batch_no: str = Field(min_length=1, max_length=40)
    expires_on: date
    quantity: int = Field(ge=1, le=100000)


class DispenseIn(BaseModel):
    prescription_id: int
    batch_id: int
    quantity: int = Field(ge=1, le=10000)
    completes: bool
    confirm_name_differs: bool = False


class AdmitIn(BaseModel):
    bed_id: int


class InvoiceLineIn(BaseModel):
    """No price: the server takes it from the price list."""
    code: str = Field(max_length=40)
    quantity: int = Field(ge=1, le=1000)


class CareGrantIn(BaseModel):
    email: EmailStr
    scopes: list[Literal["appointments", "care", "bills"]] = Field(min_length=1, max_length=3)
    days: int = Field(ge=1, le=365)


class TwinAssumptions(BaseModel):
    """Invented inputs. The limits keep one experiment to a few seconds of work."""
    hours: int = Field(8, ge=1, le=12)
    arrivals_per_hour: float = Field(12, ge=1, le=60)
    clerks: int = Field(2, ge=1, le=20)
    nurses: int = Field(2, ge=1, le=20)
    doctors: int = Field(3, ge=1, le=30)
    technicians: int = Field(1, ge=1, le=20)
    pharmacists: int = Field(1, ge=1, le=20)
    beds: int = Field(6, ge=1, le=200)
    register_minutes: float = Field(5, gt=0, le=120)
    intake_minutes: float = Field(8, gt=0, le=120)
    consult_minutes: float = Field(12, gt=0, le=120)
    lab_minutes: float = Field(15, gt=0, le=240)
    pharmacy_minutes: float = Field(5, gt=0, le=120)
    bed_hours: float = Field(24, gt=0, le=240)
    lab_share: float = Field(0.3, ge=0, le=1)
    pharmacy_share: float = Field(0.6, ge=0, le=1)
    admit_share: float = Field(0.05, ge=0, le=1)
    runs: int = Field(20, ge=5, le=50)
    seed: int = Field(1, ge=0, le=1_000_000)


class TwinIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    assumptions: TwinAssumptions = Field(default_factory=TwinAssumptions)


class CaseIn(BaseModel):
    patient_id: int | None = None
    data: dict[str, str | int]


class MoveIn(BaseModel):
    status: str = Field(max_length=20)
    note: str = Field("", max_length=500)


class ScribeIn(BaseModel):
    transcript: str = Field(min_length=10, max_length=8000)
    use_ai: bool = False


class SourceIn(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    publisher: str = Field(min_length=2, max_length=200)
    url: str = Field("", max_length=500, pattern=r"^$|^https?://")
    licence: str = Field(min_length=2, max_length=120)
    body: str = Field(min_length=40, max_length=60000)


class MonitorIn(BaseModel):
    device: Literal["pulse", "oxygen", "temperature"]


class SignalIn(BaseModel):
    kind: Literal["join", "offer", "answer", "bye"]
    payload: str = Field("", max_length=20000)

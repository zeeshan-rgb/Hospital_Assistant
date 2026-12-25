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
    purpose: Literal["records", "handover", "ai"]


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

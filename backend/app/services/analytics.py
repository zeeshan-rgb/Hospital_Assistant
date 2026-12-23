"""Operational figures, computed from stored rows on every request. Nothing is estimated or predicted."""
from collections import Counter
from datetime import date, datetime, timedelta
from statistics import median

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import AIMessage, Appointment, Availability, Doctor
from .appointments import tz


def build(db: Session, first: date, last: date, department_id: int | None = None) -> dict:
    """`first` and `last` are hospital-local days, both included."""
    start = datetime.combine(first, datetime.min.time(), tz())
    end = datetime.combine(last + timedelta(days=1), datetime.min.time(), tz())
    days = [first + timedelta(days=i) for i in range((last - first).days + 1)]

    doctors = [d for d in db.scalars(select(Doctor).where(Doctor.is_approved)).unique()
               if department_id in (None, d.department_id)]
    ids = {d.id for d in doctors}
    rows = [a for a in db.scalars(select(Appointment).where(
        Appointment.starts_at >= start, Appointment.starts_at < end)).unique()
        if department_id in (None, a.doctor.department_id)]
    held = [a for a in rows if a.status != "cancelled"]  # time that was actually taken up

    # Offered time uses today's weekly schedule for every day in the range: past schedules are not stored.
    weekdays = Counter(day.weekday() for day in days)
    offered: Counter = Counter()
    for w in db.scalars(select(Availability).where(Availability.doctor_id.in_(ids))):
        minutes = (w.end_time.hour * 60 + w.end_time.minute) - (w.start_time.hour * 60 + w.start_time.minute)
        offered[w.doctor_id] += minutes // w.slot_minutes * w.slot_minutes * weekdays[w.weekday]

    def used(appointments: list[Appointment]) -> int:
        return sum(int((a.ends_at - a.starts_at).total_seconds() // 60) for a in appointments)

    def share(part: float, whole: float) -> float | None:
        return round(part / whole, 4) if whole else None  # no denominator means no figure, not zero

    per_doctor = []
    for d in doctors:
        mine = [a for a in rows if a.doctor_id == d.id]
        taken = used([a for a in mine if a.status != "cancelled"])
        per_doctor.append({"doctor": d.user.full_name, "department": d.department.name, "appointments": len(mine),
                           "cancelled": sum(a.status == "cancelled" for a in mine), "booked_minutes": taken,
                           "offered_minutes": offered[d.id], "utilization": share(taken, offered[d.id])})

    by_day = Counter(a.starts_at.astimezone(tz()).date() for a in held)
    by_hour = Counter((t.weekday(), t.hour) for t in (a.starts_at.astimezone(tz()) for a in held))
    cancelled = len(rows) - len(held)
    lead = [(a.starts_at.astimezone(tz()).date() - a.created_at.astimezone(tz()).date()).days for a in held]

    return {
        "from": first, "to": last,
        "totals": {"appointments": len(rows), "booked": sum(a.status == "booked" for a in rows),
                   "completed": sum(a.status == "completed" for a in rows), "cancelled": cancelled,
                   "cancellation_rate": share(cancelled, len(rows)),
                   "utilization": share(used([a for a in held if a.doctor_id in ids]), sum(offered.values())),
                   "median_days_booked_ahead": median(lead) if lead else None},
        "daily": [{"day": day, "appointments": by_day[day]} for day in days],
        "departments": [{"name": name, "appointments": n}
                        for name, n in Counter(a.doctor.department.name for a in held).most_common()],
        "hours": [{"weekday": w, "hour": h, "appointments": n} for (w, h), n in sorted(by_hour.items())],
        "doctors": sorted(per_doctor, key=lambda d: (-(d["utilization"] or 0), d["doctor"])),
    }


def assistant_use(db: Session, first: date, last: date) -> dict:
    """Counts of replies by kind and rating. Message text is never read into this report."""
    start = datetime.combine(first, datetime.min.time(), tz())
    end = datetime.combine(last + timedelta(days=1), datetime.min.time(), tz())
    metas = db.scalars(select(AIMessage.meta).where(
        AIMessage.role == "assistant", AIMessage.created_at >= start, AIMessage.created_at < end)).all()
    ratings = Counter(m.get("feedback") for m in metas)
    return {"replies": len(metas), "kinds": dict(Counter(m.get("kind", "unknown") for m in metas)),
            "helpful": ratings["up"], "not_helpful": ratings["down"]}

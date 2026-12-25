from datetime import date

from sqlalchemy import func, select, text

from app.models import Appointment, Consultation, Patient, User
from scripts import seed
from scripts.generate import DOMAIN, generate

DAY = date(2027, 1, 6)


def snapshot(db):
    return (db.execute(select(User.email, User.full_name).order_by(User.email)).all(),
            db.execute(select(Appointment.starts_at, Appointment.status, Appointment.reason, Appointment.doctor_id,
                              Appointment.patient_id).order_by(Appointment.starts_at, Appointment.doctor_id)).all())


def rebuild(db, **options):
    db.rollback()
    db.execute(text("truncate users, departments restart identity cascade"))
    db.commit()
    seed.run()
    counts = generate(db, patients=15, today=DAY, **options)
    return counts, snapshot(db)


def test_same_seed_gives_the_same_hospital_and_all_of_it_is_marked(db):
    counts, first = rebuild(db, seed=7)
    assert rebuild(db, seed=7)[1] == first
    assert rebuild(db, seed=8)[1] != first

    invented = select(Patient.id).join(Patient.user).where(User.email.endswith(DOMAIN))
    assert db.scalar(select(func.count()).select_from(Appointment).where(~Appointment.patient_id.in_(invented))) == 0
    assert all(n.endswith("(synthetic)") for n in db.scalars(select(User.full_name)
                                                              .where(User.email.endswith(DOMAIN))))
    assert db.scalar(select(func.count()).select_from(Consultation)) > 0


def test_scenarios_differ_as_described(db):
    normal, _ = rebuild(db, seed=1)
    busy, _ = rebuild(db, seed=1, scenario="busy")
    cancelled, _ = rebuild(db, seed=1, scenario="cancellations")

    def total(c):
        return c["booked"] + c["completed"] + c["cancelled"]

    assert total(busy) > total(normal) * 1.4
    assert cancelled["cancelled"] / total(cancelled) > 2 * normal["cancelled"] / total(normal)

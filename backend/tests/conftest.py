import os
import tempfile
from datetime import datetime, timedelta, timezone

import pytest

from scripts.devdb import start

# Must happen before the application reads its settings.
os.environ["DATABASE_URL"] = start("hospital_test")
os.environ["SECRET_KEY"] = "test-only-secret-key-0123456789abcdef"
os.environ["STORAGE_DIR"] = tempfile.mkdtemp()
os.environ["LLM_PROVIDER"] = "none"
os.environ["SEMANTIC_SEARCH"] = "false"  # tests must not depend on a downloaded model

from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select, text  # noqa: E402

from alembic import command  # noqa: E402
from app import security  # noqa: E402
from app.db import get_engine, get_sessionmaker  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Doctor, User  # noqa: E402
from scripts import seed  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def schema():
    with get_engine().begin() as c:
        c.execute(text("drop schema public cascade; create schema public"))
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture(autouse=True)
def fresh():
    with get_engine().begin() as c:
        tables = c.execute(text("select string_agg(quote_ident(tablename), ',') from pg_tables "
                                "where schemaname='public' and tablename <> 'alembic_version'")).scalar()
        c.execute(text(f"truncate {tables} restart identity cascade"))
    security.reset_rate_limits()
    seed.run()


@pytest.fixture
def db():
    with get_sessionmaker()() as session:
        yield session


def client() -> TestClient:
    return TestClient(app, headers={"x-requested-with": "hospital-app"})


def signed_in(email: str) -> TestClient:
    c = client()
    r = c.post("/api/auth/login", json={"email": email, "password": seed.DEMO_PASSWORD})
    assert r.status_code == 200, r.text
    return c


def register(email: str, role: str = "patient") -> TestClient:
    c = client()
    r = c.post("/api/auth/register", json={"email": email, "password": "another-long-password",
                                           "full_name": "Second Person", "role": role, "accept_privacy": True})
    assert r.status_code == 201, r.text
    return c


@pytest.fixture
def patient():
    return signed_in("patient@demo.example.com")


@pytest.fixture
def doctor():
    return signed_in("asha@demo.example.com")


@pytest.fixture
def other_doctor():
    return signed_in("imran@demo.example.com")


@pytest.fixture
def admin():
    return signed_in("admin@demo.example.com")


@pytest.fixture
def doctor_id(db):
    return db.scalar(select(Doctor.id).join(Doctor.user).where(User.email == "asha@demo.example.com"))


def free_slot(c: TestClient, doctor_id: int, index: int = 0, days: int = 1) -> str:
    """A future slot; skips Sunday, when the demo doctors do not work."""
    day = datetime.now(timezone.utc).date() + timedelta(days=days)
    while True:
        slots = c.get(f"/api/doctors/{doctor_id}/slots", params={"day": day.isoformat()}).json()
        if slots:
            return slots[index]["starts_at"]
        day += timedelta(days=1)


def book(c: TestClient, doctor_id: int, starts_at: str):
    return c.post("/api/appointments", json={"doctor_id": doctor_id, "starts_at": starts_at,
                                             "reason": "Check-up", "confirm": True})

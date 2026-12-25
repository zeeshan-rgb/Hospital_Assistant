"""Run the API locally:  python -m scripts.dev [--seed]"""
import os
import secrets
import sys
from pathlib import Path

import uvicorn
from alembic.config import Config
from dotenv import dotenv_values

from alembic import command

from .devdb import start

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


def ensure_secret_key(env_file: Path = ENV_FILE) -> None:
    """Keeps the key from the environment or .env. Without one, makes a random key for this run only,
    so that sessions are never signed with a key that anyone can read in the repository."""
    if not (os.environ.get("SECRET_KEY") or dotenv_values(env_file).get("SECRET_KEY")):
        os.environ["SECRET_KEY"] = secrets.token_urlsafe(48)


if __name__ == "__main__":
    name = "hospital_synthetic" if "--synthetic" in sys.argv else "hospital"  # see scripts/generate.py
    os.environ.setdefault("DATABASE_URL", start(name))
    ensure_secret_key()
    os.environ.setdefault("TRUST_PROXY", "true")
    command.upgrade(Config("alembic.ini"), "head")
    if "--seed" in sys.argv:
        from . import seed
        seed.run()
    uvicorn.run("app.main:app", host="127.0.0.1", port=int(os.environ.get("PORT", "8010")))

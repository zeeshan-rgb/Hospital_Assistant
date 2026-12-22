"""Run the API locally:  python -m scripts.dev [--seed]"""
import os
import sys

import uvicorn
from alembic.config import Config

from alembic import command

from .devdb import start

if __name__ == "__main__":
    os.environ.setdefault("DATABASE_URL", start())
    os.environ.setdefault("SECRET_KEY", "local-development-only-key-not-for-deployment")
    os.environ.setdefault("TRUST_PROXY", "true")
    command.upgrade(Config("alembic.ini"), "head")
    if "--seed" in sys.argv:
        from . import seed
        seed.run()
    uvicorn.run("app.main:app", host="127.0.0.1", port=int(os.environ.get("PORT", "8010")))

"""Run from backend/:  python -m scripts.retention --conversation-days 90 --audit-days 365 [--apply]"""
import argparse
import os

from app.db import get_db
from app.services.retention import purge


def positive(text: str) -> int:
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("use at least 1 day")
    return value


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--conversation-days", type=positive)
    parser.add_argument("--audit-days", type=positive)
    parser.add_argument("--apply", action="store_true", help="delete; without this it only counts")
    args = parser.parse_args()
    if "DATABASE_URL" not in os.environ:  # the local development database, as scripts.dev uses it
        from .devdb import start

        os.environ["DATABASE_URL"] = start()
        os.environ.setdefault("SECRET_KEY", "local-development-only-key-not-for-deployment")
    db = next(get_db())
    found = purge(db, args.conversation_days, args.audit_days, args.apply)
    print(("Deleted: " if args.apply else "Would delete (add --apply): "), found)

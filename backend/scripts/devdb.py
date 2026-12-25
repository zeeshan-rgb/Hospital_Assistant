"""A local PostgreSQL + pgvector for development and tests, without Docker (uses the pgserver package)."""
import subprocess
import time
from pathlib import Path

import pgserver

DATA = Path(__file__).resolve().parents[2] / ".pgdata"
ATTEMPTS = 6


def start(database: str = "hospital") -> str:
    for attempt in range(ATTEMPTS):
        try:
            server = pgserver.get_server(DATA, cleanup_mode="stop")
            if "1 row" not in server.psql(f"select 1 from pg_database where datname='{database}'"):
                server.psql(f"create database {database}")
            break
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError, AssertionError):
            # Recovery after a forced stop can outlast pgserver's 10 s wait. It keeps the half-started
            # handle and would return it again, so forget it before trying again.
            if attempt == ATTEMPTS - 1:
                raise
            pgserver.postgres_server.PostgresServer._instances.pop(DATA.resolve(), None)
            time.sleep(10)
    start.server = server  # keep the handle alive for the life of the process
    return server.get_uri(database=database).replace("postgresql://", "postgresql+psycopg://", 1)

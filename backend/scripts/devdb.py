"""A local PostgreSQL + pgvector for development and tests, without Docker (uses the pgserver package)."""
import subprocess
import time
from pathlib import Path

import pgserver

DATA = Path(__file__).resolve().parents[2] / ".pgdata"


def start(database: str = "hospital") -> str:
    try:
        server = pgserver.get_server(DATA, cleanup_mode="stop")
    except subprocess.TimeoutExpired:  # recovery after a forced stop can outlast pgserver's 10 s wait
        time.sleep(20)
        server = pgserver.get_server(DATA, cleanup_mode="stop")
    if "1 row" not in server.psql(f"select 1 from pg_database where datname='{database}'"):
        server.psql(f"create database {database}")
    start.server = server  # keep the handle alive for the life of the process
    return server.get_uri(database=database).replace("postgresql://", "postgresql+psycopg://", 1)

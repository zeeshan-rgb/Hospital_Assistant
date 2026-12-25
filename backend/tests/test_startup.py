"""How the local start behaves: the signing key, and a database that is still recovering."""
import os

import pytest

from scripts import dev, devdb


def test_local_start_never_uses_a_published_key(monkeypatch, tmp_path):
    env = tmp_path / ".env"
    monkeypatch.delenv("SECRET_KEY")
    env.write_text("SECRET_KEY=the-key-from-the-env-file-0123456789\n")
    dev.ensure_secret_key(env)
    assert "SECRET_KEY" not in os.environ  # left for the settings to read from .env

    env.write_text("SECRET_KEY=\n")
    dev.ensure_secret_key(env)
    first = os.environ.pop("SECRET_KEY")
    dev.ensure_secret_key(env)
    assert len(first) >= 32 and os.environ["SECRET_KEY"] != first


class Handle:
    def psql(self, _):
        return "1 row"

    def get_uri(self, database):
        return f"postgresql://localhost/{database}"


def test_start_retries_while_the_database_recovers(monkeypatch):
    calls = []

    def get_server(*_, **__):
        calls.append(1)
        if len(calls) < 3:
            raise AssertionError
        return Handle()

    monkeypatch.setattr(devdb.pgserver, "get_server", get_server)
    monkeypatch.setattr(devdb.time, "sleep", lambda _: None)
    monkeypatch.setattr(devdb.start, "server", getattr(devdb.start, "server", None), raising=False)
    assert devdb.start("x") == "postgresql+psycopg://localhost/x" and len(calls) == 3

    calls.clear()
    monkeypatch.setattr(devdb.pgserver, "get_server", lambda *_, **__: (_ for _ in ()).throw(AssertionError()))
    with pytest.raises(AssertionError):
        devdb.start("x")

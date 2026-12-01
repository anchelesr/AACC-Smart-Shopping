"""PostgreSQL connection at start: transient failures are retried, a permanent failure is still raised. No server needed."""
import psycopg
import pytest

from shopping.db import PgConnection


class FakeRaw:
    autocommit = True


def test_retries_a_transient_failure_and_then_connects(monkeypatch):
    calls = []

    def connect(dsn):
        calls.append(dsn)
        if len(calls) < 3:
            raise psycopg.OperationalError("failed to resolve host 'postgres'")
        return FakeRaw()

    monkeypatch.setattr(psycopg, "connect", connect)
    waits = []
    conn = PgConnection("postgresql://x", sleep=waits.append)
    assert len(calls) == 3 and waits == [PgConnection.CONNECT_DELAY_S] * 2 and conn.raw.autocommit is False


def test_a_permanent_failure_is_raised_after_the_last_attempt(monkeypatch):
    calls = []
    monkeypatch.setattr(psycopg, "connect", lambda dsn: calls.append(1) or (_ for _ in ()).throw(psycopg.OperationalError("down")))
    with pytest.raises(psycopg.OperationalError):
        PgConnection("postgresql://x", sleep=lambda s: None)
    assert len(calls) == PgConnection.CONNECT_ATTEMPTS


def test_other_errors_are_not_retried(monkeypatch):
    calls = []

    def connect(dsn):
        calls.append(1)
        raise ValueError("bad dsn")

    monkeypatch.setattr(psycopg, "connect", connect)
    with pytest.raises(ValueError):
        PgConnection("postgresql://x", sleep=lambda s: None)
    assert len(calls) == 1

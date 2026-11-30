import sqlite3
from datetime import date

import pytest

from app import checks, db

DAY = date(2026, 11, 30)


@pytest.fixture
def conn() -> sqlite3.Connection:
    connection = db.connect(":memory:")
    db.init_db(connection)
    return connection


def prayer(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT id FROM daily_check WHERE name = 'Prayer'").fetchone()["id"]


def test_check_starts_not_done(conn: sqlite3.Connection) -> None:
    assert [(c.name, c.done) for c in checks.checks_for_day(conn, DAY)] == [("Prayer", False)]


def test_toggle_ticks_then_unticks(conn: sqlite3.Connection) -> None:
    assert checks.toggle_check(conn, prayer(conn), DAY) is True
    assert checks.checks_for_day(conn, DAY)[0].done
    assert checks.toggle_check(conn, prayer(conn), DAY) is False
    assert not checks.checks_for_day(conn, DAY)[0].done


def test_tick_only_counts_for_that_day(conn: sqlite3.Connection) -> None:
    checks.toggle_check(conn, prayer(conn), DAY)
    assert not checks.checks_for_day(conn, date(2026, 12, 1))[0].done


def test_archived_check_is_hidden_and_cannot_be_ticked(conn: sqlite3.Connection) -> None:
    conn.execute("UPDATE daily_check SET is_active = 0")
    assert checks.checks_for_day(conn, DAY) == []
    with pytest.raises(ValueError):
        checks.toggle_check(conn, prayer(conn), DAY)

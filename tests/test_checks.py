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


def test_add_rename_archive_restore_check(conn: sqlite3.Connection) -> None:
    new_id = checks.add_check(conn, " Read  10 pages ")
    checks.rename_check(conn, new_id, "Read 20 pages")
    assert [c.name for c in checks.checks_for_day(conn, DAY)] == ["Prayer", "Read 20 pages"]
    checks.set_check_active(conn, new_id, False)
    assert [c.name for c in checks.checks_for_day(conn, DAY)] == ["Prayer"]
    checks.set_check_active(conn, new_id, True)
    assert len(checks.checks_for_day(conn, DAY)) == 2


@pytest.mark.parametrize("name", ["", "prayer", "x" * 41])
def test_refuses_bad_or_duplicate_check_names(conn: sqlite3.Connection, name: str) -> None:
    with pytest.raises(ValueError):
        checks.add_check(conn, name)


def test_archiving_keeps_past_ticks(conn: sqlite3.Connection) -> None:
    checks.toggle_check(conn, prayer(conn), DAY)
    checks.set_check_active(conn, prayer(conn), False)
    checks.set_check_active(conn, prayer(conn), True)
    assert checks.checks_for_day(conn, DAY)[0].done


def test_ticked_days_and_earliest_tick(conn: sqlite3.Connection) -> None:
    assert checks.earliest_tick(conn) is None
    checks.toggle_check(conn, prayer(conn), date(2026, 11, 28))
    checks.toggle_check(conn, prayer(conn), date(2026, 11, 30))
    assert checks.ticked_days(conn, prayer(conn)) == {date(2026, 11, 28), date(2026, 11, 30)}
    assert checks.earliest_tick(conn) == date(2026, 11, 28)

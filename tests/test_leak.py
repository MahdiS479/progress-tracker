import sqlite3
from datetime import date

import pytest

from app import db, leak

TODAY = date(2026, 11, 30)
YESTERDAY = date(2026, 11, 29)


@pytest.fixture
def conn() -> sqlite3.Connection:
    connection = db.connect(":memory:")
    db.init_db(connection)
    return connection


def test_day_without_entry_is_missing_not_zero(conn: sqlite3.Connection) -> None:
    assert leak.get_leak(conn, YESTERDAY) is None


def test_zero_is_a_real_entry(conn: sqlite3.Connection) -> None:
    leak.set_leak(conn, YESTERDAY, 0, TODAY)
    assert leak.get_leak(conn, YESTERDAY) == 0


def test_saving_again_replaces_the_number(conn: sqlite3.Connection) -> None:
    leak.set_leak(conn, YESTERDAY, 95, TODAY)
    leak.set_leak(conn, YESTERDAY, 80, TODAY)
    assert leak.get_leak(conn, YESTERDAY) == 80


def test_clear_makes_the_day_missing_again(conn: sqlite3.Connection) -> None:
    leak.set_leak(conn, YESTERDAY, 95, TODAY)
    leak.clear_leak(conn, YESTERDAY)
    assert leak.get_leak(conn, YESTERDAY) is None


def test_refuses_future_day(conn: sqlite3.Connection) -> None:
    with pytest.raises(ValueError):
        leak.set_leak(conn, date(2026, 12, 1), 10, TODAY)


@pytest.mark.parametrize("minutes", [-1, 1441])
def test_refuses_impossible_minutes(conn: sqlite3.Connection, minutes: int) -> None:
    with pytest.raises(ValueError):
        leak.set_leak(conn, YESTERDAY, minutes, TODAY)


def test_leaks_between_returns_only_entered_days_in_range(conn: sqlite3.Connection) -> None:
    leak.set_leak(conn, date(2026, 11, 20), 10, TODAY)
    leak.set_leak(conn, YESTERDAY, 0, TODAY)
    leak.set_leak(conn, TODAY, 45, TODAY)
    assert leak.leaks_between(conn, date(2026, 11, 23), TODAY) == {YESTERDAY: 0, TODAY: 45}

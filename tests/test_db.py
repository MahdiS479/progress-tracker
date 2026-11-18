import sqlite3

import pytest

from app import db


@pytest.fixture
def conn() -> sqlite3.Connection:
    connection = db.connect(":memory:")
    db.init_db(connection)
    return connection


def test_seed_creates_categories_in_order(conn: sqlite3.Connection) -> None:
    names = [r["name"] for r in conn.execute("SELECT name FROM category ORDER BY sort_order")]
    assert names == ["Study", "Contract work", "Swedish", "Gym", "Projects"]


def test_seed_creates_targets(conn: sqlite3.Connection) -> None:
    rows = conn.execute(
        "SELECT c.name, t.kind, t.value FROM target t JOIN category c ON c.id = t.category_id "
        "ORDER BY c.name"
    ).fetchall()
    assert [tuple(r) for r in rows] == [("Gym", "weekly_days", 4), ("Swedish", "daily_minutes", 30)]


def test_seed_creates_prayer_check(conn: sqlite3.Connection) -> None:
    names = [r["name"] for r in conn.execute("SELECT name FROM daily_check")]
    assert names == ["Prayer"]


def test_init_db_twice_does_not_duplicate_seed(conn: sqlite3.Connection) -> None:
    db.init_db(conn)
    assert conn.execute("SELECT COUNT(*) FROM category").fetchone()[0] == 5
    assert conn.execute("SELECT COUNT(*) FROM target").fetchone()[0] == 2
    assert conn.execute("SELECT COUNT(*) FROM daily_check").fetchone()[0] == 1


def test_database_refuses_two_running_sessions(conn: sqlite3.Connection) -> None:
    insert = (
        "INSERT INTO session (category_id, start_utc, source) "
        "VALUES (1, '2026-11-18T09:00:00+00:00', 'timer')"
    )
    conn.execute(insert)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(insert)

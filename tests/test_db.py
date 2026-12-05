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


def test_new_database_gets_bright_colours_and_needs_no_migration(conn: sqlite3.Connection) -> None:
    colors = [r["color"] for r in conn.execute("SELECT color FROM category ORDER BY sort_order")]
    assert colors == ["#0A84FF", "#FF9F0A", "#30D158", "#FF375F", "#BF5AF2"]
    assert db.schema_version(conn) == db.SCHEMA_VERSION


def old_database() -> sqlite3.Connection:
    """A database as it was before Milestone 4b: old colours, version 0."""
    connection = db.connect(":memory:")
    connection.executescript(db.SCHEMA)
    for order, (name, color) in enumerate(
        [("Study", "#4C72B0"), ("Swedish", "#55a868"), ("Reading", "#123456")]  # lower case from the colour picker
    ):
        connection.execute("INSERT INTO category (name, color, sort_order) VALUES (?, ?, ?)", (name, color, order))
    return connection


def test_migration_swaps_old_default_colours_and_keeps_hand_picked_ones() -> None:
    connection = old_database()
    db.init_db(connection)
    colors = {r["name"]: r["color"] for r in connection.execute("SELECT name, color FROM category")}
    assert colors == {"Study": "#0A84FF", "Swedish": "#30D158", "Reading": "#123456"}
    assert db.schema_version(connection) == 1


def test_migration_runs_only_once() -> None:
    connection = old_database()
    db.init_db(connection)
    # Later, Mahdi picks an old default colour by hand. A restart must not change it.
    connection.execute("UPDATE category SET color = '#4C72B0' WHERE name = 'Reading'")
    db.init_db(connection)
    assert connection.execute("SELECT color FROM category WHERE name = 'Reading'").fetchone()["color"] == "#4C72B0"

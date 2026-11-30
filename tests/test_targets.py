import sqlite3

import pytest

from app import db, targets


@pytest.fixture
def conn() -> sqlite3.Connection:
    connection = db.connect(":memory:")
    db.init_db(connection)
    return connection


def cid(conn: sqlite3.Connection, name: str) -> int:
    return conn.execute("SELECT id FROM category WHERE name = ?", (name,)).fetchone()["id"]


def target_id(conn: sqlite3.Connection, name: str) -> int:
    return next(t.id for t in targets.active_targets(conn) if t.category_name == name)


def test_seeded_targets_are_active(conn: sqlite3.Connection) -> None:
    assert [(t.category_name, t.kind, t.value) for t in targets.active_targets(conn)] == [
        ("Swedish", "daily_minutes", 30),
        ("Gym", "weekly_days", 4),
    ]


def test_change_value(conn: sqlite3.Connection) -> None:
    targets.update_target_value(conn, target_id(conn, "Swedish"), 45)
    assert targets.active_targets(conn)[0].value == 45


@pytest.mark.parametrize("name, value", [("Swedish", 0), ("Swedish", 1441), ("Gym", 8)])
def test_refuses_values_out_of_range(conn: sqlite3.Connection, name: str, value: int) -> None:
    with pytest.raises(ValueError):
        targets.update_target_value(conn, target_id(conn, name), value)


def test_turn_off_hides_from_today_but_keeps_it(conn: sqlite3.Connection) -> None:
    gym = target_id(conn, "Gym")
    targets.set_target_active(conn, gym, False)
    assert [t.category_name for t in targets.active_targets(conn)] == ["Swedish"]
    assert len(targets.all_targets(conn)) == 2


def test_add_target(conn: sqlite3.Connection) -> None:
    targets.add_target(conn, cid(conn, "Study"), "daily_minutes", 120)
    assert ("Study", 120) in [(t.category_name, t.value) for t in targets.active_targets(conn)]


def test_one_target_per_kind_per_category(conn: sqlite3.Connection) -> None:
    with pytest.raises(ValueError):
        targets.add_target(conn, cid(conn, "Swedish"), "daily_minutes", 60)
    targets.add_target(conn, cid(conn, "Swedish"), "weekly_days", 5)  # other kind is fine


def test_target_on_archived_category_is_hidden_from_today(conn: sqlite3.Connection) -> None:
    conn.execute("UPDATE category SET is_active = 0 WHERE name = 'Gym'")
    assert [t.category_name for t in targets.active_targets(conn)] == ["Swedish"]
    with pytest.raises(ValueError):
        targets.add_target(conn, cid(conn, "Gym"), "daily_minutes", 30)

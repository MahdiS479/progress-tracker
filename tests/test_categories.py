import sqlite3
from datetime import datetime, timezone

import pytest

from app import categories, db, sessions

NOW = datetime(2026, 11, 30, 9, 0, tzinfo=timezone.utc)


@pytest.fixture
def conn() -> sqlite3.Connection:
    connection = db.connect(":memory:")
    db.init_db(connection)
    return connection


def names(cats: list[categories.Category]) -> list[str]:
    return [c.name for c in cats]


def cid(conn: sqlite3.Connection, name: str) -> int:
    return next(c.id for c in categories.all_categories(conn) if c.name == name)


def test_add_category_goes_to_the_end(conn: sqlite3.Connection) -> None:
    categories.add_category(conn, "  Reading  ", "#123456")
    assert names(categories.active_categories(conn))[-1] == "Reading"


@pytest.mark.parametrize("name", ["", "   ", "x" * 41, "swedish", "STUDY"])
def test_add_category_refuses_bad_or_duplicate_names(conn: sqlite3.Connection, name: str) -> None:
    with pytest.raises(ValueError):
        categories.add_category(conn, name, "#123456")


def test_duplicate_check_understands_swedish_letters(conn: sqlite3.Connection) -> None:
    categories.add_category(conn, "Övning", "#123456")
    with pytest.raises(ValueError):
        categories.add_category(conn, "övning", "#123456")


def test_add_category_refuses_bad_colour(conn: sqlite3.Connection) -> None:
    with pytest.raises(ValueError):
        categories.add_category(conn, "Reading", "red")


def test_rename_and_recolour(conn: sqlite3.Connection) -> None:
    categories.update_category(conn, cid(conn, "Projects"), "Side projects", "#000000")
    renamed = next(c for c in categories.all_categories(conn) if c.name == "Side projects")
    assert renamed.color == "#000000"


def test_rename_to_its_own_name_with_other_case_is_allowed(conn: sqlite3.Connection) -> None:
    categories.update_category(conn, cid(conn, "Gym"), "GYM", "#C44E52")
    assert "GYM" in names(categories.all_categories(conn))


def test_move_up_and_down(conn: sqlite3.Connection) -> None:
    categories.move_category(conn, cid(conn, "Swedish"), -1)
    assert names(categories.active_categories(conn)) == ["Study", "Swedish", "Contract work", "Gym", "Projects"]
    categories.move_category(conn, cid(conn, "Study"), +1)
    assert names(categories.active_categories(conn))[:2] == ["Swedish", "Study"]


def test_moving_the_first_one_up_changes_nothing(conn: sqlite3.Connection) -> None:
    categories.move_category(conn, cid(conn, "Study"), -1)
    assert names(categories.active_categories(conn))[0] == "Study"


def test_archive_hides_but_keeps_history(conn: sqlite3.Connection) -> None:
    gym = cid(conn, "Gym")
    sessions.quick_add(conn, gym, 60, NOW)
    categories.archive_category(conn, gym, NOW)
    assert "Gym" not in names(categories.active_categories(conn))
    assert conn.execute("SELECT COUNT(*) FROM session WHERE category_id = ?", (gym,)).fetchone()[0] == 1


def test_archive_stops_a_timer_running_in_that_category(conn: sqlite3.Connection) -> None:
    gym = cid(conn, "Gym")
    sessions.start_timer(conn, gym, NOW.replace(hour=8))
    categories.archive_category(conn, gym, NOW)
    assert sessions.running_session(conn) is None


def test_archive_leaves_a_timer_in_another_category_running(conn: sqlite3.Connection) -> None:
    sessions.start_timer(conn, cid(conn, "Study"), NOW.replace(hour=8))
    categories.archive_category(conn, cid(conn, "Gym"), NOW)
    assert sessions.running_session(conn) is not None


def test_restore_puts_category_back_at_the_end(conn: sqlite3.Connection) -> None:
    categories.archive_category(conn, cid(conn, "Study"), NOW)
    categories.restore_category(conn, cid(conn, "Study"))
    assert names(categories.active_categories(conn))[-1] == "Study"


def test_suggested_colour_is_unused(conn: sqlite3.Connection) -> None:
    used = {c.color for c in categories.all_categories(conn)}
    assert categories.suggested_color(conn) not in used

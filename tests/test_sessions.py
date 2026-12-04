import sqlite3
from datetime import date, datetime, timedelta, timezone

import pytest

from app import db, sessions

NOW = datetime(2026, 11, 18, 9, 0, tzinfo=timezone.utc)


@pytest.fixture
def conn() -> sqlite3.Connection:
    connection = db.connect(":memory:")
    db.init_db(connection)
    return connection


def category_id(conn: sqlite3.Connection, name: str) -> int:
    return conn.execute("SELECT id FROM category WHERE name = ?", (name,)).fetchone()["id"]


def count_running(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM session WHERE end_utc IS NULL").fetchone()[0]


def test_start_timer_creates_running_session(conn: sqlite3.Connection) -> None:
    started = sessions.start_timer(conn, category_id(conn, "Swedish"), NOW)
    assert started.category_name == "Swedish"
    assert started.start_utc == NOW
    assert started.end_utc is None


def test_starting_another_category_stops_the_running_one(conn: sqlite3.Connection) -> None:
    first = sessions.start_timer(conn, category_id(conn, "Swedish"), NOW)
    switch_time = NOW + timedelta(minutes=25)
    second = sessions.start_timer(conn, category_id(conn, "Study"), switch_time)

    assert count_running(conn) == 1
    assert second.category_name == "Study"
    assert second.start_utc == switch_time
    stopped = conn.execute("SELECT end_utc FROM session WHERE id = ?", (first.id,)).fetchone()
    assert stopped["end_utc"] == "2026-11-18T09:25:00+00:00"


def test_starting_the_running_category_changes_nothing(conn: sqlite3.Connection) -> None:
    first = sessions.start_timer(conn, category_id(conn, "Swedish"), NOW)
    again = sessions.start_timer(conn, category_id(conn, "Swedish"), NOW + timedelta(minutes=5))
    assert again.id == first.id
    assert again.start_utc == NOW
    assert conn.execute("SELECT COUNT(*) FROM session").fetchone()[0] == 1


def test_cannot_start_archived_category(conn: sqlite3.Connection) -> None:
    gym = category_id(conn, "Gym")
    conn.execute("UPDATE category SET is_active = 0 WHERE id = ?", (gym,))
    with pytest.raises(ValueError):
        sessions.start_timer(conn, gym, NOW)


def test_stop_timer_sets_end_time(conn: sqlite3.Connection) -> None:
    sessions.start_timer(conn, category_id(conn, "Swedish"), NOW)
    stopped = sessions.stop_timer(conn, NOW + timedelta(minutes=30))
    assert stopped is not None
    assert sessions.running_session(conn) is None
    assert count_running(conn) == 0


def test_stop_timer_with_nothing_running_returns_none(conn: sqlite3.Connection) -> None:
    assert sessions.stop_timer(conn, NOW) is None


def test_stop_running_at_earlier_time(conn: sqlite3.Connection) -> None:
    sessions.start_timer(conn, category_id(conn, "Swedish"), NOW)
    end = NOW + timedelta(hours=1)
    sessions.stop_running_at(conn, end, now_utc=NOW + timedelta(hours=6))
    [finished] = sessions.finished_sessions_for_day(conn, date(2026, 11, 18))
    assert finished.end_utc == end


def test_stop_running_at_refuses_end_before_start(conn: sqlite3.Connection) -> None:
    sessions.start_timer(conn, category_id(conn, "Swedish"), NOW)
    with pytest.raises(ValueError):
        sessions.stop_running_at(conn, NOW - timedelta(minutes=1), now_utc=NOW + timedelta(hours=5))


def test_stop_running_at_refuses_future_end(conn: sqlite3.Connection) -> None:
    sessions.start_timer(conn, category_id(conn, "Swedish"), NOW)
    later = NOW + timedelta(hours=5)
    with pytest.raises(ValueError):
        sessions.stop_running_at(conn, later + timedelta(minutes=1), now_utc=later)


def test_confirm_still_running(conn: sqlite3.Connection) -> None:
    sessions.start_timer(conn, category_id(conn, "Swedish"), NOW)
    sessions.confirm_still_running(conn)
    running = sessions.running_session(conn)
    assert running is not None and running.still_running_confirmed


def test_session_crossing_midnight_appears_on_both_days(conn: sqlite3.Connection) -> None:
    # 22:30 to 23:30 UTC is 23:30 to 00:30 in Stockholm.
    sessions.start_timer(conn, category_id(conn, "Study"), datetime(2026, 11, 17, 22, 30, tzinfo=timezone.utc))
    sessions.stop_timer(conn, datetime(2026, 11, 17, 23, 30, tzinfo=timezone.utc))
    assert len(sessions.finished_sessions_for_day(conn, date(2026, 11, 17))) == 1
    assert len(sessions.finished_sessions_for_day(conn, date(2026, 11, 18))) == 1
    assert len(sessions.finished_sessions_for_day(conn, date(2026, 11, 19))) == 0


def test_running_session_is_not_in_finished_list(conn: sqlite3.Connection) -> None:
    sessions.start_timer(conn, category_id(conn, "Study"), NOW)
    assert sessions.finished_sessions_for_day(conn, date(2026, 11, 18)) == []


def finished_session(conn: sqlite3.Connection, name: str, start: datetime, minutes: int) -> int:
    started = sessions.start_timer(conn, category_id(conn, name), start)
    sessions.stop_timer(conn, start + timedelta(minutes=minutes))
    return started.id


def test_update_session_changes_category_times_and_note(conn: sqlite3.Connection) -> None:
    session_id = finished_session(conn, "Swedish", NOW, 30)
    new_start, new_end = NOW - timedelta(minutes=10), NOW + timedelta(minutes=45)
    sessions.update_session(
        conn, session_id, category_id(conn, "Study"), new_start, new_end, "  chapter 3 ", NOW + timedelta(hours=1)
    )
    updated = sessions.get_session(conn, session_id)
    assert updated is not None
    assert (updated.category_name, updated.start_utc, updated.end_utc, updated.note) == (
        "Study", new_start, new_end, "chapter 3",
    )


def test_update_session_with_empty_note_stores_nothing(conn: sqlite3.Connection) -> None:
    session_id = finished_session(conn, "Swedish", NOW, 30)
    sessions.update_session(
        conn, session_id, category_id(conn, "Swedish"), NOW, NOW + timedelta(minutes=30), "   ", NOW + timedelta(hours=1)
    )
    updated = sessions.get_session(conn, session_id)
    assert updated is not None and updated.note is None


def test_update_session_refuses_end_before_start(conn: sqlite3.Connection) -> None:
    session_id = finished_session(conn, "Swedish", NOW, 30)
    with pytest.raises(ValueError):
        sessions.update_session(
            conn, session_id, category_id(conn, "Swedish"), NOW, NOW - timedelta(minutes=1), "", NOW + timedelta(hours=1)
        )


def test_update_session_refuses_running_timer(conn: sqlite3.Connection) -> None:
    running = sessions.start_timer(conn, category_id(conn, "Swedish"), NOW)
    with pytest.raises(ValueError):
        sessions.update_session(
            conn, running.id, running.category_id, NOW, NOW + timedelta(minutes=5), "", NOW + timedelta(hours=1)
        )


def test_update_session_can_keep_its_archived_category(conn: sqlite3.Connection) -> None:
    session_id = finished_session(conn, "Gym", NOW, 60)
    gym = category_id(conn, "Gym")
    conn.execute("UPDATE category SET is_active = 0 WHERE id = ?", (gym,))
    later = NOW + timedelta(hours=2)
    sessions.update_session(conn, session_id, gym, NOW, NOW + timedelta(minutes=50), "", later)
    # But another session cannot be moved into the archived category.
    other_id = finished_session(conn, "Study", NOW, 10)
    with pytest.raises(ValueError):
        sessions.update_session(conn, other_id, gym, NOW, NOW + timedelta(minutes=10), "", later)


def test_overlapping_sessions_are_allowed(conn: sqlite3.Connection) -> None:
    first = finished_session(conn, "Swedish", NOW, 60)
    second = finished_session(conn, "Study", NOW + timedelta(hours=2), 30)
    # Move the second session so it overlaps the first one completely.
    sessions.update_session(
        conn, second, category_id(conn, "Study"), NOW, NOW + timedelta(minutes=30), "", NOW + timedelta(hours=3)
    )
    assert sessions.get_session(conn, first) is not None
    assert len(sessions.finished_sessions_for_day(conn, date(2026, 11, 18))) == 2


def test_delete_session(conn: sqlite3.Connection) -> None:
    session_id = finished_session(conn, "Swedish", NOW, 30)
    sessions.delete_session(conn, session_id)
    assert sessions.get_session(conn, session_id) is None


def test_delete_refuses_running_timer(conn: sqlite3.Connection) -> None:
    running = sessions.start_timer(conn, category_id(conn, "Swedish"), NOW)
    with pytest.raises(ValueError):
        sessions.delete_session(conn, running.id)


def test_quick_add_creates_finished_session_ending_now(conn: sqlite3.Connection) -> None:
    added = sessions.quick_add(conn, category_id(conn, "Swedish"), 30, NOW)
    assert added.start_utc == NOW - timedelta(minutes=30)
    assert added.end_utc == NOW
    assert added.source == "quick_add"
    assert sessions.running_session(conn) is None


def test_quick_add_does_not_touch_a_running_timer(conn: sqlite3.Connection) -> None:
    running = sessions.start_timer(conn, category_id(conn, "Study"), NOW - timedelta(hours=1))
    sessions.quick_add(conn, category_id(conn, "Swedish"), 15, NOW)
    still_running = sessions.running_session(conn)
    assert still_running is not None and still_running.id == running.id


def test_quick_add_refuses_other_amounts(conn: sqlite3.Connection) -> None:
    with pytest.raises(ValueError):
        sessions.quick_add(conn, category_id(conn, "Swedish"), 45, NOW)


def test_intervals_between_includes_running_timer_up_to_now(conn: sqlite3.Connection) -> None:
    finished_session(conn, "Gym", NOW - timedelta(hours=3), 60)
    sessions.start_timer(conn, category_id(conn, "Swedish"), NOW - timedelta(minutes=20))
    intervals = sessions.intervals_between(conn, NOW - timedelta(days=1), NOW + timedelta(days=1), NOW)
    assert len(intervals) == 2
    running = next(i for i in intervals if i.category_id == category_id(conn, "Swedish"))
    assert running.end_utc == NOW


def test_earliest_start(conn: sqlite3.Connection) -> None:
    assert sessions.earliest_start(conn) is None
    first = datetime(2026, 11, 28, 9, tzinfo=timezone.utc)
    sessions.quick_add(conn, category_id(conn, "Gym"), 60, first + timedelta(days=2))
    sessions.quick_add(conn, category_id(conn, "Gym"), 60, first + timedelta(hours=1))
    assert sessions.earliest_start(conn) == first

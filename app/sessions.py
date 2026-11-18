"""Starting, stopping and listing sessions in the database.

Every function takes the connection and "now" as arguments, so tests can
control both.
"""

import sqlite3
from dataclasses import dataclass
from datetime import date, datetime

from app.categories import is_active_category
from app.clock import day_bounds_utc, from_db, to_db


@dataclass(frozen=True)
class Session:
    id: int
    category_id: int
    category_name: str
    color: str
    start_utc: datetime
    end_utc: datetime | None
    still_running_confirmed: bool


_SELECT = """
    SELECT s.id, s.category_id, c.name AS category_name, c.color,
           s.start_utc, s.end_utc, s.still_running_confirmed
    FROM session s JOIN category c ON c.id = s.category_id
"""


def _to_session(row: sqlite3.Row) -> Session:
    return Session(
        id=row["id"],
        category_id=row["category_id"],
        category_name=row["category_name"],
        color=row["color"],
        start_utc=from_db(row["start_utc"]),
        end_utc=from_db(row["end_utc"]) if row["end_utc"] else None,
        still_running_confirmed=bool(row["still_running_confirmed"]),
    )


def running_session(conn: sqlite3.Connection) -> Session | None:
    """The session with no end time, if there is one."""
    row = conn.execute(_SELECT + " WHERE s.end_utc IS NULL").fetchone()
    return _to_session(row) if row else None


def start_timer(conn: sqlite3.Connection, category_id: int, now_utc: datetime) -> Session:
    """Start a timer. A timer running in another category is stopped first.

    Starting the category that is already running changes nothing.
    """
    if not is_active_category(conn, category_id):
        raise ValueError(f"No active category with id {category_id}")
    running = running_session(conn)
    if running and running.category_id == category_id:
        return running
    if running:
        _set_end(conn, running.id, now_utc)
    conn.execute(
        "INSERT INTO session (category_id, start_utc, source) VALUES (?, ?, 'timer')",
        (category_id, to_db(now_utc)),
    )
    conn.commit()  # the stop and the start are saved together
    started = running_session(conn)
    assert started is not None
    return started


def stop_timer(conn: sqlite3.Connection, now_utc: datetime) -> Session | None:
    """Stop the running timer now. Returns None if nothing was running."""
    running = running_session(conn)
    if running is None:
        return None
    _set_end(conn, running.id, now_utc)
    conn.commit()
    return running


def stop_running_at(conn: sqlite3.Connection, end_utc: datetime, now_utc: datetime) -> None:
    """Stop the running timer at an earlier time I choose (the 4-hour check).

    The end must be after the start and not in the future.
    """
    running = running_session(conn)
    if running is None:
        raise ValueError("No timer is running.")
    if end_utc <= running.start_utc:
        raise ValueError("The end time must be after the start time.")
    if end_utc > now_utc:
        raise ValueError("The end time cannot be in the future.")
    _set_end(conn, running.id, end_utc)
    conn.commit()


def confirm_still_running(conn: sqlite3.Connection) -> None:
    """Remember that I said the running timer is still running, so I am not asked again."""
    conn.execute("UPDATE session SET still_running_confirmed = 1 WHERE end_utc IS NULL")
    conn.commit()


def finished_sessions_for_day(conn: sqlite3.Connection, day: date) -> list[Session]:
    """Finished sessions that overlap a Stockholm calendar day, oldest first.

    A session that crosses midnight appears on both days.
    """
    day_start, day_end = day_bounds_utc(day)
    rows = conn.execute(
        _SELECT
        + " WHERE s.end_utc IS NOT NULL AND s.start_utc < ? AND s.end_utc > ?"
        + " ORDER BY s.start_utc",
        (to_db(day_end), to_db(day_start)),
    ).fetchall()
    return [_to_session(r) for r in rows]


def _set_end(conn: sqlite3.Connection, session_id: int, end_utc: datetime) -> None:
    conn.execute("UPDATE session SET end_utc = ? WHERE id = ?", (to_db(end_utc), session_id))

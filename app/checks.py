"""Daily checks: habits ticked once a day, like Prayer.

A row in daily_check_log means the check was done on that date.
"""

import sqlite3
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class CheckStatus:
    id: int
    name: str
    done: bool


def checks_for_day(conn: sqlite3.Connection, day: date) -> list[CheckStatus]:
    """Active daily checks, and whether each was done on the given day."""
    rows = conn.execute(
        """
        SELECT c.id, c.name, l.check_id IS NOT NULL AS done
        FROM daily_check c
        LEFT JOIN daily_check_log l ON l.check_id = c.id AND l.date = ?
        WHERE c.is_active = 1
        ORDER BY c.id
        """,
        (day.isoformat(),),
    ).fetchall()
    return [CheckStatus(id=r["id"], name=r["name"], done=bool(r["done"])) for r in rows]


def toggle_check(conn: sqlite3.Connection, check_id: int, day: date) -> bool:
    """Tick the check for the day, or untick it if it was ticked. Returns the new state."""
    _require_active(conn, check_id)
    deleted = conn.execute(
        "DELETE FROM daily_check_log WHERE check_id = ? AND date = ?", (check_id, day.isoformat())
    ).rowcount
    if not deleted:
        conn.execute(
            "INSERT INTO daily_check_log (check_id, date) VALUES (?, ?)", (check_id, day.isoformat())
        )
    conn.commit()
    return not deleted


MAX_NAME_LENGTH = 40


@dataclass(frozen=True)
class DailyCheck:
    id: int
    name: str
    is_active: bool


def all_checks(conn: sqlite3.Connection) -> list[DailyCheck]:
    rows = conn.execute("SELECT id, name, is_active FROM daily_check ORDER BY id").fetchall()
    return [DailyCheck(id=r["id"], name=r["name"], is_active=bool(r["is_active"])) for r in rows]


def add_check(conn: sqlite3.Connection, name: str) -> int:
    clean = _check_name(conn, name, check_id=None)
    cursor = conn.execute("INSERT INTO daily_check (name) VALUES (?)", (clean,))
    conn.commit()
    assert cursor.lastrowid is not None
    return cursor.lastrowid


def rename_check(conn: sqlite3.Connection, check_id: int, name: str) -> None:
    _require_exists(conn, check_id)
    clean = _check_name(conn, name, check_id=check_id)
    conn.execute("UPDATE daily_check SET name = ? WHERE id = ?", (clean, check_id))
    conn.commit()


def set_check_active(conn: sqlite3.Connection, check_id: int, active: bool) -> None:
    """Archive or restore a check. Its ticks are kept either way."""
    _require_exists(conn, check_id)
    conn.execute("UPDATE daily_check SET is_active = ? WHERE id = ?", (int(active), check_id))
    conn.commit()


def _check_name(conn: sqlite3.Connection, name: str, check_id: int | None) -> str:
    clean = " ".join(name.split())
    if not clean:
        raise ValueError("A daily check needs a name.")
    if len(clean) > MAX_NAME_LENGTH:
        raise ValueError(f"Daily check names can be at most {MAX_NAME_LENGTH} characters.")
    if any(c.name.casefold() == clean.casefold() and c.id != check_id for c in all_checks(conn)):
        raise ValueError(f'There is already a daily check called "{clean}".')
    return clean


def _require_exists(conn: sqlite3.Connection, check_id: int) -> None:
    if conn.execute("SELECT 1 FROM daily_check WHERE id = ?", (check_id,)).fetchone() is None:
        raise ValueError("That daily check does not exist.")


def _require_active(conn: sqlite3.Connection, check_id: int) -> None:
    row = conn.execute(
        "SELECT 1 FROM daily_check WHERE id = ? AND is_active = 1", (check_id,)
    ).fetchone()
    if row is None:
        raise ValueError("That daily check is archived or does not exist.")


def ticked_days(conn: sqlite3.Connection, check_id: int) -> set[date]:
    """Every day the check was ticked."""
    rows = conn.execute("SELECT date FROM daily_check_log WHERE check_id = ?", (check_id,)).fetchall()
    return {date.fromisoformat(r["date"]) for r in rows}


def earliest_tick(conn: sqlite3.Connection) -> date | None:
    """The first day any check was ticked, or None if nothing was ever ticked."""
    row = conn.execute("SELECT MIN(date) AS first FROM daily_check_log").fetchone()
    return date.fromisoformat(row["first"]) if row["first"] else None

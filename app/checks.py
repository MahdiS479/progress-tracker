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


def _require_active(conn: sqlite3.Connection, check_id: int) -> None:
    row = conn.execute(
        "SELECT 1 FROM daily_check WHERE id = ? AND is_active = 1", (check_id,)
    ).fetchone()
    if row is None:
        raise ValueError("That daily check is archived or does not exist.")

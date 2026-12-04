"""Leaked time: minutes per day on entertainment and social apps, typed in from Screen Time.

A day with no row is "missing", which is different from a row with 0 minutes.
"""

import sqlite3
from datetime import date

MINUTES_IN_A_DAY = 24 * 60


def get_leak(conn: sqlite3.Connection, day: date) -> int | None:
    """Minutes for the day, or None if nothing has been entered (missing)."""
    row = conn.execute("SELECT minutes FROM leak_entry WHERE date = ?", (day.isoformat(),)).fetchone()
    return row["minutes"] if row else None


def set_leak(conn: sqlite3.Connection, day: date, minutes: int, today: date) -> None:
    """Save the minutes for a day, replacing any earlier number."""
    if day > today:
        raise ValueError("Leaked time cannot be entered for a future day.")
    if not 0 <= minutes <= MINUTES_IN_A_DAY:
        raise ValueError(f"Leaked time must be between 0 and {MINUTES_IN_A_DAY} minutes.")
    conn.execute(
        "INSERT INTO leak_entry (date, minutes) VALUES (?, ?) "
        "ON CONFLICT (date) DO UPDATE SET minutes = excluded.minutes",
        (day.isoformat(), minutes),
    )
    conn.commit()


def clear_leak(conn: sqlite3.Connection, day: date) -> None:
    """Remove the entry, so the day counts as missing again."""
    conn.execute("DELETE FROM leak_entry WHERE date = ?", (day.isoformat(),))
    conn.commit()


def leaks_between(conn: sqlite3.Connection, first: date, last: date) -> dict[date, int]:
    """Every entry from first to last (both included). Missing days are simply absent."""
    rows = conn.execute(
        "SELECT date, minutes FROM leak_entry WHERE date BETWEEN ? AND ?",
        (first.isoformat(), last.isoformat()),
    ).fetchall()
    return {date.fromisoformat(r["date"]): r["minutes"] for r in rows}

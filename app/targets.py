"""Targets: reading them for the Today page, and changing them from Settings."""

import sqlite3
from dataclasses import dataclass

from app.categories import is_active_category
from app.progress import Target

# Allowed values per kind: minutes in a day, days in a week.
TARGET_LIMITS: dict[str, tuple[int, int]] = {"daily_minutes": (1, 1440), "weekly_days": (1, 7)}
KIND_LABELS = {"daily_minutes": "minutes per day", "weekly_days": "days per week"}


@dataclass(frozen=True)
class TargetSetting:
    id: int
    category_name: str
    color: str
    kind: str
    value: int
    is_active: bool
    category_active: bool


def active_targets(conn: sqlite3.Connection) -> list[Target]:
    """Active targets on active categories, in category order."""
    rows = conn.execute(
        """
        SELECT t.id, t.category_id, c.name AS category_name, c.color, t.kind, t.value
        FROM target t JOIN category c ON c.id = t.category_id
        WHERE t.is_active = 1 AND c.is_active = 1
        ORDER BY c.sort_order, t.kind
        """
    ).fetchall()
    return [
        Target(
            id=r["id"],
            category_id=r["category_id"],
            category_name=r["category_name"],
            color=r["color"],
            kind=r["kind"],
            value=r["value"],
        )
        for r in rows
    ]


def all_targets(conn: sqlite3.Connection) -> list[TargetSetting]:
    """Every target, including ones that are off or on archived categories."""
    rows = conn.execute(
        """
        SELECT t.id, c.name AS category_name, c.color, t.kind, t.value, t.is_active,
               c.is_active AS category_active
        FROM target t JOIN category c ON c.id = t.category_id
        ORDER BY c.sort_order, t.kind
        """
    ).fetchall()
    return [
        TargetSetting(
            id=r["id"],
            category_name=r["category_name"],
            color=r["color"],
            kind=r["kind"],
            value=r["value"],
            is_active=bool(r["is_active"]),
            category_active=bool(r["category_active"]),
        )
        for r in rows
    ]


def add_target(conn: sqlite3.Connection, category_id: int, kind: str, value: int) -> int:
    """Add a target. A category can have at most one target of each kind."""
    _check_value(kind, value)
    if not is_active_category(conn, category_id):
        raise ValueError("Targets can only be added to active categories.")
    existing = conn.execute(
        "SELECT 1 FROM target WHERE category_id = ? AND kind = ?", (category_id, kind)
    ).fetchone()
    if existing:
        raise ValueError(f"That category already has a {KIND_LABELS[kind]} target. Change it above.")
    cursor = conn.execute(
        "INSERT INTO target (category_id, kind, value) VALUES (?, ?, ?)", (category_id, kind, value)
    )
    conn.commit()
    assert cursor.lastrowid is not None
    return cursor.lastrowid


def update_target_value(conn: sqlite3.Connection, target_id: int, value: int) -> None:
    kind = _kind_of(conn, target_id)
    _check_value(kind, value)
    conn.execute("UPDATE target SET value = ? WHERE id = ?", (value, target_id))
    conn.commit()


def set_target_active(conn: sqlite3.Connection, target_id: int, active: bool) -> None:
    """Turn a target on or off. Off targets are kept, just not shown on Today."""
    _kind_of(conn, target_id)
    conn.execute("UPDATE target SET is_active = ? WHERE id = ?", (int(active), target_id))
    conn.commit()


def _kind_of(conn: sqlite3.Connection, target_id: int) -> str:
    row = conn.execute("SELECT kind FROM target WHERE id = ?", (target_id,)).fetchone()
    if row is None:
        raise ValueError("That target does not exist.")
    return row["kind"]


def _check_value(kind: str, value: int) -> None:
    if kind not in TARGET_LIMITS:
        raise ValueError(f"Unknown target kind: {kind}")
    low, high = TARGET_LIMITS[kind]
    if not low <= value <= high:
        raise ValueError(f"A {KIND_LABELS[kind]} target must be between {low} and {high}.")

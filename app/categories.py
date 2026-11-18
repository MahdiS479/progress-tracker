"""Reading categories from the database."""

import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class Category:
    id: int
    name: str
    color: str


def active_categories(conn: sqlite3.Connection) -> list[Category]:
    """Active categories in display order."""
    rows = conn.execute(
        "SELECT id, name, color FROM category WHERE is_active = 1 ORDER BY sort_order, id"
    ).fetchall()
    return [Category(id=r["id"], name=r["name"], color=r["color"]) for r in rows]


def is_active_category(conn: sqlite3.Connection, category_id: int) -> bool:
    row = conn.execute(
        "SELECT 1 FROM category WHERE id = ? AND is_active = 1", (category_id,)
    ).fetchone()
    return row is not None

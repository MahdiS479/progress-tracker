"""Categories: reading them, and changing them from Settings.

Categories are archived (is_active = 0), never deleted, so their history is kept.
"""

import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime

from app.clock import to_db

MAX_NAME_LENGTH = 40
COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")
# Colours offered for new categories, in order. The first unused one is suggested.
# Bright iOS-style colours that stand out on the dark theme (see SPEC section 6).
PALETTE = ["#0A84FF", "#FF9F0A", "#30D158", "#FF375F", "#BF5AF2", "#AC8E68", "#5E5CE6", "#98989D", "#FFD60A", "#64D2FF"]


@dataclass(frozen=True)
class Category:
    id: int
    name: str
    color: str
    is_active: bool = True


def active_categories(conn: sqlite3.Connection) -> list[Category]:
    """Active categories in display order."""
    return [c for c in all_categories(conn) if c.is_active]


def all_categories(conn: sqlite3.Connection) -> list[Category]:
    """Every category, active and archived, in display order."""
    rows = conn.execute(
        "SELECT id, name, color, is_active FROM category ORDER BY sort_order, id"
    ).fetchall()
    return [
        Category(id=r["id"], name=r["name"], color=r["color"], is_active=bool(r["is_active"]))
        for r in rows
    ]


def is_active_category(conn: sqlite3.Connection, category_id: int) -> bool:
    row = conn.execute(
        "SELECT 1 FROM category WHERE id = ? AND is_active = 1", (category_id,)
    ).fetchone()
    return row is not None


def suggested_color(conn: sqlite3.Connection) -> str:
    """The first palette colour no category uses yet."""
    used = {c.color.upper() for c in all_categories(conn)}
    return next((color for color in PALETTE if color.upper() not in used), PALETTE[0])


def add_category(conn: sqlite3.Connection, name: str, color: str) -> int:
    """Add a category at the end of the list. Returns its id."""
    clean_name = _check_name(conn, name, category_id=None)
    _check_color(color)
    next_order = conn.execute("SELECT COALESCE(MAX(sort_order), -1) + 1 FROM category").fetchone()[0]
    cursor = conn.execute(
        "INSERT INTO category (name, color, sort_order) VALUES (?, ?, ?)",
        (clean_name, color, next_order),
    )
    conn.commit()
    assert cursor.lastrowid is not None
    return cursor.lastrowid


def update_category(conn: sqlite3.Connection, category_id: int, name: str, color: str) -> None:
    """Rename a category and/or change its colour."""
    _require_exists(conn, category_id)
    clean_name = _check_name(conn, name, category_id=category_id)
    _check_color(color)
    conn.execute(
        "UPDATE category SET name = ?, color = ? WHERE id = ?", (clean_name, color, category_id)
    )
    conn.commit()


def move_category(conn: sqlite3.Connection, category_id: int, step: int) -> None:
    """Move an active category up (step -1) or down (step +1) in the list."""
    active_ids = [c.id for c in active_categories(conn)]
    if category_id not in active_ids:
        raise ValueError("Only active categories can be moved.")
    index = active_ids.index(category_id)
    other = index + step
    if 0 <= other < len(active_ids):
        active_ids[index], active_ids[other] = active_ids[other], active_ids[index]
    archived_ids = [c.id for c in all_categories(conn) if not c.is_active]
    _renumber(conn, active_ids + archived_ids)
    conn.commit()


def archive_category(conn: sqlite3.Connection, category_id: int, now_utc: datetime) -> None:
    """Hide a category from Today. A timer running in it is stopped now."""
    _require_exists(conn, category_id)
    conn.execute(
        "UPDATE session SET end_utc = ? WHERE end_utc IS NULL AND category_id = ?",
        (to_db(now_utc), category_id),
    )
    conn.execute("UPDATE category SET is_active = 0 WHERE id = ?", (category_id,))
    conn.commit()


def restore_category(conn: sqlite3.Connection, category_id: int) -> None:
    """Bring an archived category back, at the end of the active list."""
    _require_exists(conn, category_id)
    conn.execute("UPDATE category SET is_active = 1 WHERE id = ?", (category_id,))
    others = [c.id for c in all_categories(conn) if c.id != category_id]
    active = [i for i in others if is_active_category(conn, i)]
    archived = [i for i in others if i not in active]
    _renumber(conn, active + [category_id] + archived)
    conn.commit()


def _renumber(conn: sqlite3.Connection, ordered_ids: list[int]) -> None:
    for order, category_id in enumerate(ordered_ids):
        conn.execute("UPDATE category SET sort_order = ? WHERE id = ?", (order, category_id))


def _require_exists(conn: sqlite3.Connection, category_id: int) -> None:
    if conn.execute("SELECT 1 FROM category WHERE id = ?", (category_id,)).fetchone() is None:
        raise ValueError("That category does not exist.")


def _check_name(conn: sqlite3.Connection, name: str, category_id: int | None) -> str:
    """Return the cleaned name, or refuse an empty, too long or duplicate one."""
    clean = " ".join(name.split())
    if not clean:
        raise ValueError("A category needs a name.")
    if len(clean) > MAX_NAME_LENGTH:
        raise ValueError(f"Category names can be at most {MAX_NAME_LENGTH} characters.")
    # Compared in Python: SQLite's LOWER() only knows English letters, not å, ä or ö.
    if any(c.name.casefold() == clean.casefold() and c.id != category_id for c in all_categories(conn)):
        raise ValueError(f'There is already a category called "{clean}".')
    return clean


def _check_color(color: str) -> None:
    if not COLOR_PATTERN.match(color):
        raise ValueError("Colours must look like #55A868.")

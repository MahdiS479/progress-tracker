"""Reading targets from the database."""

import sqlite3

from app.progress import Target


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

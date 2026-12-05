"""Database access: connecting, creating the tables and adding seed data.

Plain sqlite3 from the standard library. Every function takes a connection,
so tests can pass in a temporary in-memory database.
"""

import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "progress.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS category (
    id          INTEGER PRIMARY KEY,
    name        TEXT    NOT NULL UNIQUE,
    color       TEXT    NOT NULL,
    is_active   INTEGER NOT NULL DEFAULT 1,
    sort_order  INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS session (
    id                      INTEGER PRIMARY KEY,
    category_id             INTEGER NOT NULL REFERENCES category(id),
    start_utc               TEXT    NOT NULL,
    end_utc                 TEXT,
    source                  TEXT    NOT NULL CHECK (source IN ('timer', 'quick_add')),
    note                    TEXT,
    still_running_confirmed INTEGER NOT NULL DEFAULT 0
);

-- Safety net: at most one session may have no end time.
-- Every running session gives (end_utc IS NULL) = 1, so a second one is a duplicate.
CREATE UNIQUE INDEX IF NOT EXISTS one_running_session
    ON session ((end_utc IS NULL)) WHERE end_utc IS NULL;

CREATE TABLE IF NOT EXISTS target (
    id          INTEGER PRIMARY KEY,
    category_id INTEGER NOT NULL REFERENCES category(id),
    kind        TEXT    NOT NULL CHECK (kind IN ('daily_minutes', 'weekly_days')),
    value       INTEGER NOT NULL,
    is_active   INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS daily_check (
    id          INTEGER PRIMARY KEY,
    name        TEXT    NOT NULL UNIQUE,
    is_active   INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS daily_check_log (
    check_id    INTEGER NOT NULL REFERENCES daily_check(id),
    date        TEXT    NOT NULL,
    PRIMARY KEY (check_id, date)
);

CREATE TABLE IF NOT EXISTS leak_entry (
    date        TEXT    PRIMARY KEY,
    minutes     INTEGER NOT NULL CHECK (minutes >= 0)
);
"""

SEED_CATEGORIES: list[tuple[str, str]] = [
    ("Study", "#0A84FF"),
    ("Contract work", "#FF9F0A"),
    ("Swedish", "#30D158"),
    ("Gym", "#FF375F"),
    ("Projects", "#BF5AF2"),
]
SEED_TARGETS: list[tuple[str, str, int]] = [
    ("Swedish", "daily_minutes", 30),
    ("Gym", "weekly_days", 4),
]
SEED_DAILY_CHECKS: list[str] = ["Prayer"]

# Migrations: one-time changes to an existing database. SQLite keeps a number
# for us (PRAGMA user_version); each migration runs once and raises it.
SCHEMA_VERSION = 1

# Migration 1 (Milestone 4b): the old default colours, each mapped to the
# bright colour in the same position of the new palette.
OLD_TO_BRIGHT_COLORS: dict[str, str] = {
    "#4C72B0": "#0A84FF",
    "#DD8452": "#FF9F0A",
    "#55A868": "#30D158",
    "#C44E52": "#FF375F",
    "#8172B3": "#BF5AF2",
    "#937860": "#AC8E68",
    "#DA8BC3": "#5E5CE6",
    "#8C8C8C": "#98989D",
    "#CCB974": "#FFD60A",
    "#64B5CD": "#64D2FF",
}


def connect(path: Path | str) -> sqlite3.Connection:
    """Open the database. Rows can be read by column name, e.g. row["name"]."""
    # check_same_thread=False: FastAPI may open the connection on one worker
    # thread and use it on another. Each request still gets its own connection.
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """Create any missing tables, and add seed data if the database is new."""
    conn.executescript(SCHEMA)
    if _is_empty(conn):
        _seed(conn)
        _set_version(conn, SCHEMA_VERSION)  # a new database needs no migrations
    _migrate(conn)
    conn.commit()


def schema_version(conn: sqlite3.Connection) -> int:
    return conn.execute("PRAGMA user_version").fetchone()[0]


def _set_version(conn: sqlite3.Connection, version: int) -> None:
    conn.execute(f"PRAGMA user_version = {int(version)}")  # PRAGMA does not accept ? placeholders


def _migrate(conn: sqlite3.Connection) -> None:
    """Run each migration the database has not had yet, in order."""
    if schema_version(conn) < 1:
        brighten_default_colors(conn)
        _set_version(conn, 1)


def brighten_default_colors(conn: sqlite3.Connection) -> None:
    """Swap old default category colours for the bright ones. Hand-picked colours are kept.

    Upper/lower case is ignored, because the colour picker in Settings saves lower case.
    """
    for old, bright in OLD_TO_BRIGHT_COLORS.items():
        conn.execute("UPDATE category SET color = ? WHERE UPPER(color) = ?", (bright, old))


def _is_empty(conn: sqlite3.Connection) -> bool:
    return conn.execute("SELECT COUNT(*) FROM category").fetchone()[0] == 0


def _seed(conn: sqlite3.Connection) -> None:
    for order, (name, color) in enumerate(SEED_CATEGORIES):
        conn.execute(
            "INSERT INTO category (name, color, sort_order) VALUES (?, ?, ?)",
            (name, color, order),
        )
    for category_name, kind, value in SEED_TARGETS:
        conn.execute(
            "INSERT INTO target (category_id, kind, value) "
            "SELECT id, ?, ? FROM category WHERE name = ?",
            (kind, value, category_name),
        )
    for check_name in SEED_DAILY_CHECKS:
        conn.execute("INSERT INTO daily_check (name) VALUES (?)", (check_name,))

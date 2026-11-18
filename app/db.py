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
    ("Study", "#4C72B0"),
    ("Contract work", "#DD8452"),
    ("Swedish", "#55A868"),
    ("Gym", "#C44E52"),
    ("Projects", "#8172B3"),
]
SEED_TARGETS: list[tuple[str, str, int]] = [
    ("Swedish", "daily_minutes", 30),
    ("Gym", "weekly_days", 4),
]
SEED_DAILY_CHECKS: list[str] = ["Prayer"]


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
    conn.commit()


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

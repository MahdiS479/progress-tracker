"""Web pieces shared by every page: templates and a database connection per request."""

import sqlite3
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import Annotated

from fastapi import Depends
from fastapi.templating import Jinja2Templates

from app import db

APP_DIR = Path(__file__).parent
DB_PATH: Path = db.DEFAULT_DB_PATH  # tests point this at a temporary file

templates = Jinja2Templates(directory=APP_DIR / "templates")


def get_conn() -> Iterator[sqlite3.Connection]:
    """A dependency: gives each request its own database connection, then closes it."""
    conn = db.connect(DB_PATH)
    try:
        yield conn
    finally:
        conn.close()


Conn = Annotated[sqlite3.Connection, Depends(get_conn)]

# What <input type="datetime-local"> sends: with seconds if step="1", otherwise without.
FORM_MINUTE_FORMAT = "%Y-%m-%dT%H:%M"
FORM_SECOND_FORMAT = "%Y-%m-%dT%H:%M:%S"


def parse_form_time(text: str) -> datetime | None:
    """Read a datetime-local form value. Returns None if it is not a valid time."""
    for fmt in (FORM_SECOND_FORMAT, FORM_MINUTE_FORMAT):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None

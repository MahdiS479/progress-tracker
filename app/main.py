"""The web app: creates FastAPI and defines the pages and buttons.

Routes stay thin: they call functions in sessions.py and render a template.
"""

import sqlite3
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Annotated, Any
from urllib.parse import parse_qs

from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app import db, sessions
from app.categories import active_categories
from app.clock import now_utc, stockholm_local_to_utc, to_stockholm, today_in_stockholm
from app.timer import elapsed, format_duration, needs_still_running_check

APP_DIR = Path(__file__).parent
DB_PATH: Path = db.DEFAULT_DB_PATH  # tests point this at a temporary file
FORM_TIME_FORMAT = "%Y-%m-%dT%H:%M"  # what <input type="datetime-local"> uses


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Runs once when the server starts: make sure the database is ready."""
    conn = db.connect(DB_PATH)
    try:
        db.init_db(conn)
    finally:
        conn.close()
    yield


app = FastAPI(title="Progress Tracker", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
templates = Jinja2Templates(directory=APP_DIR / "templates")


def get_conn() -> Iterator[sqlite3.Connection]:
    """A dependency: gives each request its own database connection, then closes it."""
    conn = db.connect(DB_PATH)
    try:
        yield conn
    finally:
        conn.close()


Conn = Annotated[sqlite3.Connection, Depends(get_conn)]


# ---------- Pages and buttons ----------


@app.get("/", response_class=HTMLResponse)
def today_page(request: Request, conn: Conn) -> HTMLResponse:
    """The whole Today page."""
    return templates.TemplateResponse(request, "today.html", today_context(conn, now_utc()))


@app.post("/timer/start/{category_id}", response_class=HTMLResponse)
def start(category_id: int, request: Request, conn: Conn) -> HTMLResponse:
    try:
        sessions.start_timer(conn, category_id, now_utc())
    except ValueError as error:
        return render_body(request, conn, str(error))
    return render_body(request, conn)


@app.post("/timer/stop", response_class=HTMLResponse)
def stop(request: Request, conn: Conn) -> HTMLResponse:
    sessions.stop_timer(conn, now_utc())
    return render_body(request, conn)


@app.post("/timer/confirm", response_class=HTMLResponse)
def confirm(request: Request, conn: Conn) -> HTMLResponse:
    sessions.confirm_still_running(conn)
    return render_body(request, conn)


@app.post("/timer/stop-at", response_class=HTMLResponse)
async def stop_at(request: Request, conn: Conn) -> HTMLResponse:
    # The form arrives as "end_local=2026-11-18T14%3A30". parse_qs decodes it.
    form = parse_qs((await request.body()).decode())
    end_local = parse_form_time(form.get("end_local", [""])[0])
    if end_local is None:
        return render_body(request, conn, "Please enter a valid time.")
    try:
        sessions.stop_running_at(conn, stockholm_local_to_utc(end_local), now_utc())
    except ValueError as error:
        return render_body(request, conn, str(error))
    return render_body(request, conn)


def render_body(request: Request, conn: sqlite3.Connection, error: str | None = None) -> HTMLResponse:
    """Only the part of the page that changes. HTMX swaps it into the page."""
    return templates.TemplateResponse(
        request, "_today_body.html", today_context(conn, now_utc(), error)
    )


# ---------- Preparing values for the templates ----------


def today_context(conn: sqlite3.Connection, now: datetime, error: str | None = None) -> dict[str, Any]:
    """Everything the Today templates need, already formatted for display."""
    today = today_in_stockholm(now)
    running = sessions.running_session(conn)
    return {
        "today": today.strftime("%A %d %B %Y"),
        "categories": active_categories(conn),
        "running": running_view(running, now, today) if running else None,
        "sessions": [
            session_view(s, today) for s in sessions.finished_sessions_for_day(conn, today)
        ],
        "error": error,
    }


def running_view(session: sessions.Session, now: datetime, today: date) -> dict[str, Any]:
    return {
        "category_id": session.category_id,
        "category_name": session.category_name,
        "color": session.color,
        "started": time_label(session.start_utc, today),
        "start_iso": session.start_utc.isoformat(),
        "elapsed": format_duration(elapsed(session.start_utc, now)),
        "show_check": needs_still_running_check(
            session.start_utc, now, session.still_running_confirmed
        ),
        "start_input": to_stockholm(session.start_utc).strftime(FORM_TIME_FORMAT),
        "now_input": to_stockholm(now).strftime(FORM_TIME_FORMAT),
    }


def session_view(session: sessions.Session, today: date) -> dict[str, Any]:
    assert session.end_utc is not None
    return {
        "category_name": session.category_name,
        "color": session.color,
        "start": time_label(session.start_utc, today),
        "end": time_label(session.end_utc, today),
        "duration": format_duration(session.end_utc - session.start_utc),
    }


def time_label(moment_utc: datetime, today: date) -> str:
    """Stockholm time as 14:30, with the date added if it is not today."""
    local = to_stockholm(moment_utc)
    return local.strftime("%H:%M") if local.date() == today else local.strftime("%d %b %H:%M")


def parse_form_time(text: str) -> datetime | None:
    try:
        return datetime.strptime(text, FORM_TIME_FORMAT)
    except ValueError:
        return None

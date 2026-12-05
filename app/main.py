"""The web app: creates FastAPI and defines the Today page and its buttons.

Routes stay thin: they call functions in sessions.py (and friends) and render a template.
"""

import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import date, datetime, timedelta
from typing import Annotated, Any

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from app import checks, dashboard_routes, db, leak, sessions, settings_routes, web
from app.categories import Category, active_categories
from app.clock import day_bounds_utc, now_utc, stockholm_local_to_utc, to_stockholm, today_in_stockholm
from app.progress import TargetProgress, target_progress, week_start
from app.rings import ring_layout
from app.targets import active_targets
from app.timer import elapsed, format_duration, needs_still_running_check
from app.web import FORM_MINUTE_FORMAT, FORM_SECOND_FORMAT, Conn, parse_form_time, templates


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Runs once when the server starts: make sure the database is ready."""
    conn = db.connect(web.DB_PATH)
    try:
        db.init_db(conn)
    finally:
        conn.close()
    yield


app = FastAPI(title="Progress Tracker", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=web.APP_DIR / "static"), name="static")
app.include_router(settings_routes.router)
app.include_router(dashboard_routes.router)


# ---------- Today page ----------


@app.get("/", response_class=HTMLResponse)
def today_page(request: Request, conn: Conn) -> HTMLResponse:
    """The whole Today page."""
    return templates.TemplateResponse(request, "today.html", today_context(conn, now_utc()))


@app.get("/today/body", response_class=HTMLResponse)
def today_body(request: Request, conn: Conn) -> HTMLResponse:
    """Just the changing part, e.g. after pressing Cancel."""
    return render_body(request, conn)


def render_body(
    request: Request,
    conn: sqlite3.Connection,
    *,
    error: str | None = None,
    message: str | None = None,
    editing_id: int | None = None,
) -> HTMLResponse:
    """Only the part of the page that changes. HTMX swaps it into the page."""
    context = today_context(conn, now_utc(), error=error, message=message, editing_id=editing_id)
    return templates.TemplateResponse(request, "_today_body.html", context)


# ---------- Timer ----------


@app.post("/timer/start/{category_id}", response_class=HTMLResponse)
def start(category_id: int, request: Request, conn: Conn) -> HTMLResponse:
    try:
        sessions.start_timer(conn, category_id, now_utc())
    except ValueError as error:
        return render_body(request, conn, error=str(error))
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
def stop_at(
    request: Request, conn: Conn, end_local: Annotated[str, Form()] = ""
) -> HTMLResponse:
    end = parse_form_time(end_local)
    if end is None:
        return render_body(request, conn, error="Please enter a valid time.")
    try:
        sessions.stop_running_at(conn, stockholm_local_to_utc(end), now_utc())
    except ValueError as error:
        return render_body(request, conn, error=str(error))
    return render_body(request, conn)


# ---------- Quick-add ----------


@app.post("/quick-add/{category_id}/{minutes}", response_class=HTMLResponse)
def quick_add(category_id: int, minutes: int, request: Request, conn: Conn) -> HTMLResponse:
    try:
        added = sessions.quick_add(conn, category_id, minutes, now_utc())
    except ValueError as error:
        return render_body(request, conn, error=str(error))
    return render_body(request, conn, message=f"Added {minutes} min of {added.category_name}.")


# ---------- Daily checks ----------


@app.post("/checks/{check_id}/toggle", response_class=HTMLResponse)
def toggle_check(check_id: int, request: Request, conn: Conn) -> HTMLResponse:
    try:
        checks.toggle_check(conn, check_id, today_in_stockholm(now_utc()))
    except ValueError as error:
        return render_body(request, conn, error=str(error))
    return render_body(request, conn)


# ---------- Leaked phone time ----------


@app.post("/leak", response_class=HTMLResponse)
def save_leak(
    request: Request, conn: Conn, day: Annotated[str, Form()], minutes: Annotated[str, Form()]
) -> HTMLResponse:
    entry_day, entry_minutes = parse_date(day), parse_int(minutes)
    if entry_day is None or entry_minutes is None:
        return render_body(request, conn, error="Please enter a day and a whole number of minutes.")
    try:
        leak.set_leak(conn, entry_day, entry_minutes, today_in_stockholm(now_utc()))
    except ValueError as error:
        return render_body(request, conn, error=str(error))
    return render_body(
        request, conn, message=f"Saved {entry_minutes} min of phone time for {entry_day:%a %d %b}."
    )


@app.post("/leak/{day}/clear", response_class=HTMLResponse)
def clear_leak(day: date, request: Request, conn: Conn) -> HTMLResponse:
    leak.clear_leak(conn, day)
    return render_body(request, conn)


def parse_date(text: str) -> date | None:
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def parse_int(text: str) -> int | None:
    try:
        return int(text)
    except ValueError:
        return None


# ---------- Editing and deleting sessions ----------


@app.get("/sessions/{session_id}/edit", response_class=HTMLResponse)
def edit_session(session_id: int, request: Request, conn: Conn) -> HTMLResponse:
    """Show today's list with this one row turned into a form."""
    return render_body(request, conn, editing_id=session_id)


@app.post("/sessions/{session_id}", response_class=HTMLResponse)
def save_session(
    session_id: int,
    request: Request,
    conn: Conn,
    category_id: Annotated[int, Form()],
    start_local: Annotated[str, Form()],
    end_local: Annotated[str, Form()],
    note: Annotated[str, Form()] = "",
) -> HTMLResponse:
    start_time, end_time = parse_form_time(start_local), parse_form_time(end_local)
    if start_time is None or end_time is None:
        return render_body(
            request, conn, error="Please enter a valid start and end time.", editing_id=session_id
        )
    try:
        sessions.update_session(
            conn,
            session_id,
            category_id,
            stockholm_local_to_utc(start_time),
            stockholm_local_to_utc(end_time),
            note,
            now_utc(),
        )
    except ValueError as error:
        return render_body(request, conn, error=str(error), editing_id=session_id)
    return render_body(request, conn, message="Session saved.")


@app.post("/sessions/{session_id}/delete", response_class=HTMLResponse)
def delete_session(session_id: int, request: Request, conn: Conn) -> HTMLResponse:
    try:
        sessions.delete_session(conn, session_id)
    except ValueError as error:
        return render_body(request, conn, error=str(error))
    return render_body(request, conn, message="Session deleted.")


# ---------- Preparing values for the templates ----------


def today_context(
    conn: sqlite3.Connection,
    now: datetime,
    *,
    error: str | None = None,
    message: str | None = None,
    editing_id: int | None = None,
) -> dict[str, Any]:
    """Everything the Today templates need, already formatted for display."""
    today = today_in_stockholm(now)
    running = sessions.running_session(conn)
    categories = active_categories(conn)
    targets = targets_view(conn, now, today)
    check_rows = checks_view(checks.checks_for_day(conn, today))
    return {
        "today": today.strftime("%A %d %B %Y"),
        "categories": categories,
        "quick_add_minutes": sessions.QUICK_ADD_MINUTES,
        "targets": targets,
        "checks": check_rows,
        "rings": rings_view(targets, check_rows),
        **leak_context(conn, today),
        "running": running_view(running, now, today) if running else None,
        "sessions": [
            session_view(s, today, categories, editing=(s.id == editing_id))
            for s in sessions.finished_sessions_for_day(conn, today)
        ],
        "error": error,
        "message": message,
    }


TARGET_UNITS = {"daily_minutes": "min today", "weekly_days": "days this week"}


def targets_view(conn: sqlite3.Connection, now: datetime, today: date) -> list[dict[str, Any]]:
    """Progress for each active target, counted from Monday of this week up to now."""
    window_start, _ = day_bounds_utc(week_start(today))
    _, window_end = day_bounds_utc(today)
    intervals = sessions.intervals_between(conn, window_start, window_end, now)
    return [progress_view(p) for p in target_progress(active_targets(conn), intervals, today)]


def progress_view(progress: TargetProgress) -> dict[str, Any]:
    target = progress.target
    return {
        "name": target.category_name,
        "color": target.color,
        "done": progress.done,
        "value": target.value,
        "unit": TARGET_UNITS[target.kind],
        "met": progress.met,
        "percent": min(100, round(100 * progress.done / target.value)) if target.value else 100,
    }


# Daily checks have no category colour; each gets one of these, in order.
CHECK_COLORS = ["#64D2FF", "#FFD60A", "#5E5CE6", "#AC8E68", "#98989D"]


def checks_view(statuses: list[checks.CheckStatus]) -> list[dict[str, Any]]:
    return [
        {"id": c.id, "name": c.name, "done": c.done, "color": CHECK_COLORS[i % len(CHECK_COLORS)]}
        for i, c in enumerate(statuses)
    ]


def rings_view(targets: list[dict[str, Any]], check_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """One ring per target, then one per daily check (full when ticked)."""
    fractions = [t["done"] / t["value"] if t["value"] else 1.0 for t in targets]
    fractions += [1.0 if c["done"] else 0.0 for c in check_rows]
    colors = [t["color"] for t in targets] + [c["color"] for c in check_rows]
    return [{"color": color, **asdict(ring)} for ring, color in zip(ring_layout(fractions), colors)]


def leak_context(conn: sqlite3.Connection, today: date) -> dict[str, Any]:
    """Yesterday's and today's phone time, and defaults for the entry form."""
    yesterday = today - timedelta(days=1)
    days = [("Yesterday", yesterday), ("Today", today)]
    return {
        "leak_days": [
            {"label": label, "iso": day.isoformat(), "minutes": leak.get_leak(conn, day)}
            for label, day in days
        ],
        "leak_default_day": yesterday.isoformat(),
        "leak_max_day": today.isoformat(),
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
        "start_input": to_stockholm(session.start_utc).strftime(FORM_MINUTE_FORMAT),
        "now_input": to_stockholm(now).strftime(FORM_MINUTE_FORMAT),
    }


def session_view(
    session: sessions.Session, today: date, categories: list[Category], editing: bool
) -> dict[str, Any]:
    assert session.end_utc is not None
    view: dict[str, Any] = {
        "id": session.id,
        "category_id": session.category_id,
        "category_name": session.category_name,
        "color": session.color,
        "note": session.note,
        "is_quick_add": session.source == "quick_add",
        "start": time_label(session.start_utc, today),
        "end": time_label(session.end_utc, today),
        "duration": format_duration(session.end_utc - session.start_utc),
        "editing": editing,
    }
    if editing:
        view["start_input"] = to_stockholm(session.start_utc).strftime(FORM_SECOND_FORMAT)
        view["end_input"] = to_stockholm(session.end_utc).strftime(FORM_SECOND_FORMAT)
        view["category_options"] = category_options(categories, session)
    return view


def category_options(categories: list[Category], session: sessions.Session) -> list[dict[str, Any]]:
    """Active categories, plus the session's own category if it has been archived."""
    options = [{"id": c.id, "name": c.name} for c in categories]
    if all(c.id != session.category_id for c in categories):
        options.append({"id": session.category_id, "name": f"{session.category_name} (archived)"})
    return options


def time_label(moment_utc: datetime, today: date) -> str:
    """Stockholm time as 14:30, with the date added if it is not today."""
    local = to_stockholm(moment_utc)
    return local.strftime("%H:%M") if local.date() == today else local.strftime("%d %b %H:%M")

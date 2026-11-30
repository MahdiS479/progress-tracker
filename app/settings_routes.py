"""The Settings page: categories (and, later in this file, targets and daily checks).

An APIRouter is a group of routes kept in its own file; main.py plugs it into the app.
"""

import sqlite3
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse

from app import categories
from app.clock import now_utc, today_in_stockholm
from app.web import Conn, templates

router = APIRouter(prefix="/settings")


@router.get("", response_class=HTMLResponse)
def settings_page(request: Request, conn: Conn) -> HTMLResponse:
    return templates.TemplateResponse(request, "settings.html", settings_context(conn))


def render_settings(
    request: Request, conn: sqlite3.Connection, *, error: str | None = None, message: str | None = None
) -> HTMLResponse:
    """Only the changing part of the Settings page."""
    context = settings_context(conn, error=error, message=message)
    return templates.TemplateResponse(request, "_settings_body.html", context)


def settings_context(
    conn: sqlite3.Connection, *, error: str | None = None, message: str | None = None
) -> dict[str, Any]:
    all_cats = categories.all_categories(conn)
    return {
        "today": today_in_stockholm(now_utc()).strftime("%A %d %B %Y"),
        "active_categories": [c for c in all_cats if c.is_active],
        "archived_categories": [c for c in all_cats if not c.is_active],
        "suggested_color": categories.suggested_color(conn),
        "error": error,
        "message": message,
    }


# ---------- Categories ----------


@router.post("/categories", response_class=HTMLResponse)
def add_category(
    request: Request, conn: Conn, name: Annotated[str, Form()] = "", color: Annotated[str, Form()] = ""
) -> HTMLResponse:
    try:
        categories.add_category(conn, name, color)
    except ValueError as error:
        return render_settings(request, conn, error=str(error))
    return render_settings(request, conn, message=f'Added "{name.strip()}".')


@router.post("/categories/{category_id}", response_class=HTMLResponse)
def update_category(
    category_id: int,
    request: Request,
    conn: Conn,
    name: Annotated[str, Form()] = "",
    color: Annotated[str, Form()] = "",
) -> HTMLResponse:
    try:
        categories.update_category(conn, category_id, name, color)
    except ValueError as error:
        return render_settings(request, conn, error=str(error))
    return render_settings(request, conn, message="Category saved.")


@router.post("/categories/{category_id}/move/{direction}", response_class=HTMLResponse)
def move_category(
    category_id: int, direction: Literal["up", "down"], request: Request, conn: Conn
) -> HTMLResponse:
    try:
        categories.move_category(conn, category_id, -1 if direction == "up" else 1)
    except ValueError as error:
        return render_settings(request, conn, error=str(error))
    return render_settings(request, conn)


@router.post("/categories/{category_id}/archive", response_class=HTMLResponse)
def archive_category(category_id: int, request: Request, conn: Conn) -> HTMLResponse:
    try:
        categories.archive_category(conn, category_id, now_utc())
    except ValueError as error:
        return render_settings(request, conn, error=str(error))
    return render_settings(request, conn)


@router.post("/categories/{category_id}/restore", response_class=HTMLResponse)
def restore_category(category_id: int, request: Request, conn: Conn) -> HTMLResponse:
    try:
        categories.restore_category(conn, category_id)
    except ValueError as error:
        return render_settings(request, conn, error=str(error))
    return render_settings(request, conn)

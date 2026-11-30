"""The Settings page: categories, targets and daily checks.

An APIRouter is a group of routes kept in its own file; main.py plugs it into the app.
"""

import sqlite3
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse

from app import categories, checks, targets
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
        "targets": targets.all_targets(conn),
        "kind_labels": targets.KIND_LABELS,
        "target_limits": targets.TARGET_LIMITS,
        "active_checks": [c for c in checks.all_checks(conn) if c.is_active],
        "archived_checks": [c for c in checks.all_checks(conn) if not c.is_active],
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


# ---------- Targets ----------


@router.post("/targets", response_class=HTMLResponse)
def add_target(
    request: Request,
    conn: Conn,
    category_id: Annotated[int, Form()],
    kind: Annotated[str, Form()],
    value: Annotated[int, Form()],
) -> HTMLResponse:
    try:
        targets.add_target(conn, category_id, kind, value)
    except ValueError as error:
        return render_settings(request, conn, error=str(error))
    return render_settings(request, conn, message="Target added.")


@router.post("/targets/{target_id}", response_class=HTMLResponse)
def update_target(
    target_id: int, request: Request, conn: Conn, value: Annotated[int, Form()]
) -> HTMLResponse:
    try:
        targets.update_target_value(conn, target_id, value)
    except ValueError as error:
        return render_settings(request, conn, error=str(error))
    return render_settings(request, conn, message="Target saved.")


@router.post("/targets/{target_id}/{state}", response_class=HTMLResponse)
def switch_target(
    target_id: int, state: Literal["on", "off"], request: Request, conn: Conn
) -> HTMLResponse:
    try:
        targets.set_target_active(conn, target_id, state == "on")
    except ValueError as error:
        return render_settings(request, conn, error=str(error))
    return render_settings(request, conn)


# ---------- Daily checks ----------


@router.post("/checks", response_class=HTMLResponse)
def add_check(request: Request, conn: Conn, name: Annotated[str, Form()] = "") -> HTMLResponse:
    try:
        checks.add_check(conn, name)
    except ValueError as error:
        return render_settings(request, conn, error=str(error))
    return render_settings(request, conn, message=f'Added "{name.strip()}".')


@router.post("/checks/{check_id}", response_class=HTMLResponse)
def rename_check(
    check_id: int, request: Request, conn: Conn, name: Annotated[str, Form()] = ""
) -> HTMLResponse:
    try:
        checks.rename_check(conn, check_id, name)
    except ValueError as error:
        return render_settings(request, conn, error=str(error))
    return render_settings(request, conn, message="Daily check saved.")


@router.post("/checks/{check_id}/{action}", response_class=HTMLResponse)
def archive_or_restore_check(
    check_id: int, action: Literal["archive", "restore"], request: Request, conn: Conn
) -> HTMLResponse:
    try:
        checks.set_check_active(conn, check_id, action == "restore")
    except ValueError as error:
        return render_settings(request, conn, error=str(error))
    return render_settings(request, conn)

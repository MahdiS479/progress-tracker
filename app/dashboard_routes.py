"""The Dashboard page: KPI numbers for today and this week, streaks and charts.

The route only gathers data from the database and formats it. All the
calculations are in kpis.py and charts.py.
"""

import sqlite3
from datetime import date, datetime
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app import charts, checks, kpis, leak, sessions
from app.categories import all_categories
from app.clock import day_bounds_utc, now_utc, today_in_stockholm
from app.progress import week_start
from app.targets import active_targets
from app.web import Conn, templates

router = APIRouter()


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard_page(request: Request, conn: Conn) -> HTMLResponse:
    return templates.TemplateResponse(request, "dashboard.html", dashboard_context(conn, now_utc()))


def dashboard_context(conn: sqlite3.Connection, now: datetime) -> dict[str, Any]:
    today = today_in_stockholm(now)
    monday = week_start(today)
    history_start = streak_history_start(conn, today)
    chart_mondays = charts.recent_mondays(today, charts.CHART_WEEKS)
    heatmap_start = charts.recent_mondays(today, charts.HEATMAP_WEEKS)[0]
    first_needed = min(history_start, heatmap_start)
    by_day = kpis.time_by_day(
        sessions.intervals_between(conn, day_bounds_utc(first_needed)[0], day_bounds_utc(today)[1], now)
    )
    leaks = leak.leaks_between(conn, chart_mondays[0], today)
    periods = {"today": [today], "week": kpis.days_between(monday, today)}
    return {
        "today": today.strftime("%A %d %B %Y"),
        "week_label": f"{monday:%a %d %b} – {today:%a %d %b}",
        "work": {name: kpis.format_minutes(kpis.working_minutes(by_day, days)) for name, days in periods.items()},
        "category_rows": category_rows(conn, by_day, periods),
        "leak": {name: leak_view(by_day, leaks, days, today) for name, days in periods.items()},
        "streaks": streak_rows(conn, by_day, history_start, today),
        "chart_data": chart_data(conn, by_day, leaks, chart_mondays, today),
        "heatmap": heatmap_view(by_day, today),
        "heat_levels": HEAT_LEVEL_NAMES,
    }


def streak_history_start(conn: sqlite3.Connection, today: date) -> date:
    """The earliest day with a session or a tick. Today if there is neither."""
    first_session = sessions.earliest_start(conn)
    candidates = [today, checks.earliest_tick(conn)]
    if first_session is not None:
        candidates.append(today_in_stockholm(first_session))
    return min(d for d in candidates if d is not None)


def category_rows(
    conn: sqlite3.Connection, by_day: kpis.TimeByDay, periods: dict[str, list[date]]
) -> list[dict[str, Any]]:
    """Every active category, plus archived ones that have time in a period."""
    minutes = {name: kpis.minutes_per_category(by_day, days) for name, days in periods.items()}
    rows = []
    for category in all_categories(conn):
        values = {name: per_cat.get(category.id, 0) for name, per_cat in minutes.items()}
        if category.is_active or any(values.values()):
            rows.append({
                "name": category.name,
                "color": category.color,
                "archived": not category.is_active,
                **{name: kpis.format_minutes(m) for name, m in values.items()},
            })
    return rows


def leak_view(by_day: kpis.TimeByDay, leaks: dict[date, int], days: list[date], today: date) -> dict[str, Any]:
    summary = kpis.leak_summary(by_day, leaks, days, today)
    work, leaked = summary.work_minutes_on_leak_days, summary.leaked_minutes
    return {
        "leaked": None if leaked is None else kpis.format_minutes(leaked),
        "missing_days": summary.missing_days,
        "ratio": format_ratio(kpis.work_to_leak_ratio(work, leaked)),
        "share": format_share(kpis.work_share(work, leaked)),
    }


DASH = "–"


def format_ratio(ratio: float | None) -> str:
    return DASH if ratio is None else f"{ratio:.1f}"


def format_share(share: float | None) -> str:
    return DASH if share is None else f"{round(share * 100)} %"


def streak_rows(
    conn: sqlite3.Connection, by_day: kpis.TimeByDay, history_start: date, today: date
) -> list[dict[str, Any]]:
    """Current and best streak for every active target and active daily check."""
    days = kpis.days_between(history_start, today)
    rows = []
    for target in active_targets(conn):
        if target.kind == "daily_minutes":
            met = kpis.daily_minutes_met(by_day, target.category_id, target.value, days)
            label, unit = f"{target.category_name} {target.value} min/day", "day"
        else:
            mondays = kpis.weeks_between(history_start, today)
            met = kpis.weekly_days_met(by_day, target.category_id, target.value, mondays)
            label, unit = f"{target.category_name} {target.value} days/week", "week"
        rows.append(streak_row(label, target.color, met, unit))
    for check in checks.all_checks(conn):
        if check.is_active:
            met = kpis.check_met(checks.ticked_days(conn, check.id), days)
            rows.append(streak_row(check.name, None, met, "day"))
    return rows


def streak_row(label: str, color: str | None, met: list[bool], unit: str) -> dict[str, Any]:
    current, best = kpis.streak(met)
    return {"label": label, "color": color, "current": plural(current, unit), "best": plural(best, unit)}


def plural(count: int, unit: str) -> str:
    return f"{count} {unit}" if count == 1 else f"{count} {unit}s"


# ---------- Charts ----------

HEAT_LEVEL_NAMES = ["no time", "under 1 h", "1 to 3 h", "3 to 5 h", "5 h or more"]


def chart_data(
    conn: sqlite3.Connection, by_day: kpis.TimeByDay, leaks: dict[date, int], mondays: list[date], today: date
) -> dict[str, Any]:
    """Everything the two Chart.js charts need, as plain lists that can be turned into JSON."""
    minutes = charts.weekly_minutes(by_day, mondays, today)
    bars = []
    for category in all_categories(conn):
        weekly = minutes.get(category.id, [0] * len(mondays))
        if category.is_active or any(weekly):
            bars.append({
                "name": category.name,
                "color": category.color,
                "hours": [round(m / 60, 2) for m in weekly],
                "durations": [kpis.format_minutes(m) for m in weekly],
            })
    ratios = charts.weekly_ratios(by_day, leaks, mondays, today)
    return {
        "weeks": [f"{monday:%d %b}" for monday in mondays],
        "categories": bars,
        "ratios": [None if r is None else round(r, 2) for r in ratios],
    }


def heatmap_view(by_day: kpis.TimeByDay, today: date) -> list[list[dict[str, Any] | None]]:
    """The heatmap squares, one list per week. None is a day after today (left blank)."""
    return [
        [
            None if d is None else {"level": d.level, "title": f"{d.day:%a %d %b %Y}: {heat_title(d.minutes)}"}
            for d in week
        ]
        for week in charts.heatmap(by_day, today, charts.HEATMAP_WEEKS)
    ]


def heat_title(minutes: int) -> str:
    return kpis.format_minutes(minutes) if minutes else "no time"

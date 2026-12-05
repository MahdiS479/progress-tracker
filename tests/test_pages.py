"""Tests that go through the web app, like a browser would.

Each test points the app at a fresh temporary database file.
"""

import json
import re
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import db, main, sessions, web
from app.clock import now_utc, to_stockholm


@pytest.fixture
def db_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "test.db"
    monkeypatch.setattr(web, "DB_PATH", path)
    return path


def category_id(db_path: Path, name: str) -> int:
    conn = db.connect(db_path)
    try:
        return conn.execute("SELECT id FROM category WHERE name = ?", (name,)).fetchone()["id"]
    finally:
        conn.close()


def start_timer_hours_ago(db_path: Path, name: str, hours: int) -> None:
    conn = db.connect(db_path)
    try:
        sessions.start_timer(conn, category_id(db_path, name), now_utc() - timedelta(hours=hours))
    finally:
        conn.close()


def test_home_page_has_title_and_a_start_button_per_category(db_path: Path) -> None:
    with TestClient(main.app) as client:
        html = client.get("/").text
    assert "<title>Progress Tracker</title>" in html
    assert html.count('hx-post="/timer/start/') == 5
    assert html.count('hx-post="/quick-add/') == 15
    assert "No timer running." in html


def test_running_timer_survives_server_restart(db_path: Path) -> None:
    with TestClient(main.app) as client:
        client.post(f"/timer/start/{category_id(db_path, 'Swedish')}")
    # A new client is like restarting the server and reopening the browser.
    with TestClient(main.app) as client:
        html = client.get("/").text
    assert 'id="elapsed"' in html
    assert "Stop Swedish" in html


def test_stop_puts_session_in_todays_list(db_path: Path) -> None:
    with TestClient(main.app) as client:
        client.post(f"/timer/start/{category_id(db_path, 'Swedish')}")
        html = client.post("/timer/stop").text
    assert "No timer running." in html
    assert '<div class="s-name">Swedish' in html


def test_four_hour_check_is_shown_and_can_be_confirmed(db_path: Path) -> None:
    with TestClient(main.app) as client:
        start_timer_hours_ago(db_path, "Swedish", 5)
        assert "Is it still running?" in client.get("/").text
        client.post("/timer/confirm")
        html = client.get("/").text
    assert "Is it still running?" not in html
    assert "Stop Swedish" in html


def test_four_hour_check_can_stop_at_an_earlier_time(db_path: Path) -> None:
    with TestClient(main.app) as client:
        start_timer_hours_ago(db_path, "Swedish", 5)
        end_local = to_stockholm(now_utc() - timedelta(hours=4)).strftime("%Y-%m-%dT%H:%M")
        html = client.post("/timer/stop-at", data={"end_local": end_local}).text
    assert "No timer running." in html


def test_stop_at_refuses_a_future_time(db_path: Path) -> None:
    with TestClient(main.app) as client:
        start_timer_hours_ago(db_path, "Swedish", 5)
        future = to_stockholm(now_utc() + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M")
        html = client.post("/timer/stop-at", data={"end_local": future}).text
    assert "cannot be in the future" in html
    assert "Stop Swedish" in html


def finished_session_today(client: TestClient, db_path: Path, name: str) -> int:
    client.post(f"/timer/start/{category_id(db_path, name)}")
    client.post("/timer/stop")
    conn = db.connect(db_path)
    try:
        return conn.execute("SELECT MAX(id) FROM session").fetchone()[0]
    finally:
        conn.close()


def test_edit_session_shows_form_and_saves(db_path: Path) -> None:
    with TestClient(main.app) as client:
        session_id = finished_session_today(client, db_path, "Swedish")
        form_html = client.get(f"/sessions/{session_id}/edit").text
        assert 'name="start_local"' in form_html

        end = to_stockholm(now_utc())
        start = end - timedelta(minutes=40)
        html = client.post(
            f"/sessions/{session_id}",
            data={
                "category_id": str(category_id(db_path, "Study")),
                "start_local": start.strftime("%Y-%m-%dT%H:%M:%S"),
                "end_local": end.strftime("%Y-%m-%dT%H:%M:%S"),
                "note": "flashcards",
            },
        ).text
    assert "Session saved." in html
    assert "flashcards" in html
    assert "0:40:00" in html


def test_edit_session_with_bad_times_keeps_the_form_open(db_path: Path) -> None:
    with TestClient(main.app) as client:
        session_id = finished_session_today(client, db_path, "Swedish")
        now_local = to_stockholm(now_utc())
        html = client.post(
            f"/sessions/{session_id}",
            data={
                "category_id": str(category_id(db_path, "Swedish")),
                "start_local": now_local.strftime("%Y-%m-%dT%H:%M:%S"),
                "end_local": (now_local - timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%S"),
            },
        ).text
    assert "must be after the start" in html
    assert 'name="start_local"' in html


def test_delete_session_removes_it_from_the_list(db_path: Path) -> None:
    with TestClient(main.app) as client:
        session_id = finished_session_today(client, db_path, "Swedish")
        html = client.post(f"/sessions/{session_id}/delete").text
    assert "Session deleted." in html
    assert "Nothing logged yet today." in html


def test_quick_add_button_adds_session_to_todays_list(db_path: Path) -> None:
    with TestClient(main.app) as client:
        html = client.post(f"/quick-add/{category_id(db_path, 'Swedish')}/30").text
    assert "Added 30 min of Swedish." in html
    assert "0:30:00" in html
    assert "quick-add</span>" in html


def test_prayer_tick_toggles(db_path: Path) -> None:
    with TestClient(main.app) as client:
        client.get("/")
        conn = db.connect(db_path)
        check_id = conn.execute("SELECT id FROM daily_check WHERE name = 'Prayer'").fetchone()["id"]
        conn.close()
        ticked = client.post(f"/checks/{check_id}/toggle").text
        unticked = client.post(f"/checks/{check_id}/toggle").text
    assert 'aria-pressed="true"' in ticked
    assert 'aria-pressed="false"' in unticked


def test_leak_entry_saves_and_clears(db_path: Path) -> None:
    yesterday = (to_stockholm(now_utc()).date() - timedelta(days=1)).isoformat()
    with TestClient(main.app) as client:
        assert "missing" in client.get("/").text
        saved = client.post("/leak", data={"day": yesterday, "minutes": "95"}).text
        cleared = client.post(f"/leak/{yesterday}/clear").text
    assert "<strong>95 min</strong>" in saved
    assert "<strong>95 min</strong>" not in cleared


def test_leak_entry_rejects_bad_minutes(db_path: Path) -> None:
    yesterday = (to_stockholm(now_utc()).date() - timedelta(days=1)).isoformat()
    with TestClient(main.app) as client:
        html = client.post("/leak", data={"day": yesterday, "minutes": "lots"}).text
    assert "whole number of minutes" in html


def test_today_page_shows_target_progress(db_path: Path) -> None:
    with TestClient(main.app) as client:
        client.post(f"/quick-add/{category_id(db_path, 'Swedish')}/15")
        html = client.get("/").text
    assert "/30</strong> min today" in html  # 15, unless run just after midnight
    assert "<strong>0/4</strong> days this week" in html


def test_settings_page_lists_categories(db_path: Path) -> None:
    with TestClient(main.app) as client:
        html = client.get("/settings").text
    assert "Settings · Progress Tracker" in html
    assert 'value="Swedish"' in html


def test_settings_rename_shows_on_today(db_path: Path) -> None:
    with TestClient(main.app) as client:
        swedish = category_id(db_path, "Swedish")
        html = client.post(f"/settings/categories/{swedish}", data={"name": "Svenska", "color": "#55A868"}).text
        today = client.get("/").text
    assert "Category saved." in html
    assert "Svenska" in today


def test_settings_add_and_archive_category(db_path: Path) -> None:
    with TestClient(main.app) as client:
        client.get("/")
        added = client.post("/settings/categories", data={"name": "Reading", "color": "#123456"}).text
        assert 'value="Reading"' in added
        reading = category_id(db_path, "Reading")
        archived = client.post(f"/settings/categories/{reading}/archive").text
        today = client.get("/").text
    assert "Archived</h3>" in archived
    assert f'hx-post="/timer/start/{reading}"' not in today


def test_settings_shows_error_for_duplicate_name(db_path: Path) -> None:
    with TestClient(main.app) as client:
        html = client.post("/settings/categories", data={"name": "gym", "color": "#123456"}).text
    assert "already a category" in html


def test_settings_change_target_value_shows_on_today(db_path: Path) -> None:
    with TestClient(main.app) as client:
        client.get("/")
        conn = db.connect(db_path)
        swedish_target = conn.execute("SELECT id FROM target WHERE kind = 'daily_minutes'").fetchone()["id"]
        conn.close()
        html = client.post(f"/settings/targets/{swedish_target}", data={"value": "45"}).text
        today = client.get("/").text
    assert "Target saved." in html
    assert "/45</strong> min today" in today


def test_settings_add_daily_check_shows_on_today(db_path: Path) -> None:
    with TestClient(main.app) as client:
        html = client.post("/settings/checks", data={"name": "Read"}).text
        today = client.get("/").text
    assert "Added &#34;Read&#34;." in html  # quotes are HTML-escaped
    assert '<span class="lg-name">Read</span>' in today


def test_dashboard_shows_kpis_and_streaks(db_path: Path) -> None:
    with TestClient(main.app) as client:
        client.post(f"/quick-add/{category_id(db_path, 'Swedish')}/30")
        client.post(f"/quick-add/{category_id(db_path, 'Study')}/60")
        client.post("/checks/1/toggle")
        today = to_stockholm(now_utc()).date()
        client.post("/leak", data={"day": today.isoformat(), "minutes": "45"})
        html = client.get("/dashboard").text
    assert 'href="/dashboard" class="current"' in html
    assert '<div class="label">Today</div><div class="big">1 h 30 min</div>' in html
    assert "45 min" in html
    assert "2.0" in html  # 90 / 45
    assert "67 %" in html  # 90 / 135
    assert "Swedish 30 min/day" in html
    assert "Gym 4 days/week" in html
    assert "Prayer" in html
    # Swedish and Prayer: current and best
    assert html.count("<strong>1 day</strong>") == 2
    assert html.count('<td class="streak-best">1 day</td>') == 2


def test_dashboard_with_no_data_shows_dashes(db_path: Path) -> None:
    with TestClient(main.app) as client:
        html = client.get("/dashboard").text
    assert html.count('<div class="big">0 min</div>') == 2  # working time today and this week
    assert html.count('class="missing"') == 2
    assert "<td>Work-to-leak ratio</td><td>–</td><td>–</td>" in html


def chart_data(html: str) -> dict:
    match = re.search(r'<script type="application/json" id="chart-data">(.*?)</script>', html, re.S)
    assert match
    return json.loads(match.group(1))


def test_dashboard_shows_charts(db_path: Path) -> None:
    with TestClient(main.app) as client:
        client.post(f"/quick-add/{category_id(db_path, 'Study')}/60")
        today = to_stockholm(now_utc()).date()
        client.post("/leak", data={"day": today.isoformat(), "minutes": "30"})
        html = client.get("/dashboard").text
    assert '<script src="/static/chart.umd.min.js"></script>' in html
    assert 'id="weekly-bars"' in html and 'id="ratio-trend"' in html
    data = chart_data(html)
    assert len(data["weeks"]) == 12
    study = next(c for c in data["categories"] if c["name"] == "Study")
    assert study["hours"][-1] == 1.0 and study["durations"][-1] == "1 h 00 min"
    assert [c["name"] for c in data["categories"]] == ["Study", "Contract work", "Swedish", "Gym", "Projects"]
    assert data["ratios"] == [None] * 11 + [2.0]  # 60 / 30
    # 26 weeks of squares, minus the days after today, plus 5 in the legend
    days_after_today = 6 - today.weekday()
    assert html.count('class="heat heat-') == 26 * 7 - days_after_today + 5
    assert html.count('class="heat-blank"') == days_after_today
    assert f"{today:%a %d %b %Y}: 1 h 00 min" in html


def test_dashboard_charts_show_archived_category_only_with_time(db_path: Path) -> None:
    with TestClient(main.app) as client:
        client.get("/")
        for name in ("Reading", "Unused"):
            client.post("/settings/categories", data={"name": name, "color": "#123456"})
        reading = category_id(db_path, "Reading")
        client.post(f"/quick-add/{reading}/15")
        client.post(f"/settings/categories/{reading}/archive")
        client.post(f"/settings/categories/{category_id(db_path, 'Unused')}/archive")
        names = [c["name"] for c in chart_data(client.get("/dashboard").text)["categories"]]
    assert "Reading" in names
    assert "Unused" not in names


def test_chart_library_is_served_locally(db_path: Path) -> None:
    with TestClient(main.app) as client:
        response = client.get("/static/chart.umd.min.js")
    assert response.status_code == 200
    assert "Chart.js v4.6.2" in response.text[:200]

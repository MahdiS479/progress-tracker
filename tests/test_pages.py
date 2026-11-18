"""Tests that go through the web app, like a browser would.

Each test points the app at a fresh temporary database file.
"""

from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import db, main, sessions
from app.clock import now_utc, to_stockholm


@pytest.fixture
def db_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "test.db"
    monkeypatch.setattr(main, "DB_PATH", path)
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
    assert "</span>Swedish</td>" in html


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

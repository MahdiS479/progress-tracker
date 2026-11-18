from datetime import datetime, timedelta, timezone

from app.timer import elapsed, format_duration, needs_still_running_check

START = datetime(2026, 11, 18, 8, 0, tzinfo=timezone.utc)


def test_elapsed() -> None:
    assert elapsed(START, START + timedelta(minutes=90)) == timedelta(minutes=90)


def test_elapsed_is_never_negative() -> None:
    assert elapsed(START, START - timedelta(minutes=1)) == timedelta(0)


def test_no_check_at_exactly_four_hours() -> None:
    assert not needs_still_running_check(START, START + timedelta(hours=4), False)


def test_check_just_after_four_hours() -> None:
    assert needs_still_running_check(START, START + timedelta(hours=4, seconds=1), False)


def test_no_check_once_confirmed() -> None:
    assert not needs_still_running_check(START, START + timedelta(hours=9), True)


def test_format_duration() -> None:
    assert format_duration(timedelta(hours=1, minutes=5, seconds=9)) == "1:05:09"
    assert format_duration(timedelta(0)) == "0:00:00"

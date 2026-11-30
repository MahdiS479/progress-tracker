from datetime import date, datetime, timedelta, timezone

import pytest

from app.progress import (
    Interval,
    Target,
    days_with_time_in_week,
    minutes_on_day,
    overlap,
    target_progress,
    week_start,
)

SWEDISH, GYM = 3, 4
MONDAY = date(2026, 11, 30)


def utc(*args: int) -> datetime:
    return datetime(*args, tzinfo=timezone.utc)


def interval(category_id: int, start: datetime, minutes: int) -> Interval:
    return Interval(category_id, start, start + timedelta(minutes=minutes))


def target(category_id: int, kind: str, value: int) -> Target:
    return Target(id=1, category_id=category_id, category_name="x", color="#000", kind=kind, value=value)


def test_overlap() -> None:
    assert overlap(utc(2026, 1, 1, 10), utc(2026, 1, 1, 12), utc(2026, 1, 1, 11), utc(2026, 1, 1, 13)) == timedelta(hours=1)
    assert overlap(utc(2026, 1, 1, 10), utc(2026, 1, 1, 11), utc(2026, 1, 1, 12), utc(2026, 1, 1, 13)) == timedelta(0)


def test_minutes_on_day_sums_one_category() -> None:
    intervals = [
        interval(SWEDISH, utc(2026, 11, 30, 8), 15),
        interval(SWEDISH, utc(2026, 11, 30, 12), 5),
        interval(GYM, utc(2026, 11, 30, 9), 60),
    ]
    assert minutes_on_day(intervals, SWEDISH, MONDAY) == 20


def test_session_crossing_midnight_is_split() -> None:
    # 22:30 to 23:30 UTC on 30 Nov is 23:30 to 00:30 in Stockholm.
    intervals = [interval(SWEDISH, utc(2026, 11, 30, 22, 30), 60)]
    assert minutes_on_day(intervals, SWEDISH, MONDAY) == 30
    assert minutes_on_day(intervals, SWEDISH, date(2026, 12, 1)) == 30


def test_partial_minutes_are_rounded_down() -> None:
    start = utc(2026, 11, 30, 8)
    intervals = [Interval(SWEDISH, start, start + timedelta(minutes=4, seconds=59))]
    assert minutes_on_day(intervals, SWEDISH, MONDAY) == 4


@pytest.mark.parametrize(
    "day, monday",
    [(date(2026, 11, 30), date(2026, 11, 30)), (date(2026, 12, 6), date(2026, 11, 30)), (date(2026, 12, 7), date(2026, 12, 7))],
)
def test_week_starts_on_monday(day: date, monday: date) -> None:
    assert week_start(day) == monday


def test_gym_days_count_each_day_once() -> None:
    intervals = [
        interval(GYM, utc(2026, 11, 30, 7), 60),
        interval(GYM, utc(2026, 11, 30, 17), 30),  # same day again
        interval(GYM, utc(2026, 12, 2, 7), 60),
        interval(SWEDISH, utc(2026, 12, 3, 7), 60),  # other category
        interval(GYM, utc(2026, 11, 29, 7), 60),  # last week (Sunday)
    ]
    assert days_with_time_in_week(intervals, GYM, date(2026, 12, 3)) == 2


def test_target_progress_for_both_kinds() -> None:
    intervals = [interval(SWEDISH, utc(2026, 12, 2, 8), 20), interval(GYM, utc(2026, 11, 30, 7), 60)]
    swedish, gym = target_progress(
        [target(SWEDISH, "daily_minutes", 30), target(GYM, "weekly_days", 4)], intervals, date(2026, 12, 2)
    )
    assert (swedish.done, swedish.met) == (20, False)
    assert (gym.done, gym.met) == (1, False)


def test_target_met_at_exactly_the_value() -> None:
    [progress] = target_progress(
        [target(SWEDISH, "daily_minutes", 30)], [interval(SWEDISH, utc(2026, 11, 30, 8), 30)], MONDAY
    )
    assert progress.met

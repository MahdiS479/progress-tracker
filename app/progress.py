"""Target progress calculations. Pure functions: no database, no web code.

Sessions come in as simple time intervals. A session that crosses midnight is
split at Stockholm midnight when counting a day (the stored row is not split).
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta

from app.clock import day_bounds_utc

DAYS_IN_WEEK = 7


@dataclass(frozen=True)
class Interval:
    """A block of logged time. For a running timer, end_utc is "now"."""

    category_id: int
    start_utc: datetime
    end_utc: datetime


@dataclass(frozen=True)
class Target:
    id: int
    category_id: int
    category_name: str
    color: str
    kind: str  # "daily_minutes" or "weekly_days"
    value: int


@dataclass(frozen=True)
class TargetProgress:
    target: Target
    done: int
    met: bool


def overlap(start: datetime, end: datetime, window_start: datetime, window_end: datetime) -> timedelta:
    """How much of [start, end) falls inside [window_start, window_end)."""
    return max(min(end, window_end) - max(start, window_start), timedelta(0))


def minutes_on_day(intervals: list[Interval], category_id: int, day: date) -> int:
    """Whole minutes logged in a category on a Stockholm calendar day."""
    day_start, day_end = day_bounds_utc(day)
    total = sum(
        (overlap(i.start_utc, i.end_utc, day_start, day_end) for i in intervals if i.category_id == category_id),
        timedelta(0),
    )
    return int(total.total_seconds() // 60)


def week_start(day: date) -> date:
    """The Monday of the week the day is in (weeks start on Monday)."""
    return day - timedelta(days=day.weekday())


def has_time_on_day(intervals: list[Interval], category_id: int, day: date) -> bool:
    day_start, day_end = day_bounds_utc(day)
    return any(
        overlap(i.start_utc, i.end_utc, day_start, day_end) > timedelta(0)
        for i in intervals
        if i.category_id == category_id
    )


def days_with_time_in_week(intervals: list[Interval], category_id: int, day_in_week: date) -> int:
    """How many days of the week have at least one session in the category."""
    monday = week_start(day_in_week)
    days = (monday + timedelta(days=n) for n in range(DAYS_IN_WEEK))
    return sum(1 for d in days if has_time_on_day(intervals, category_id, d))


def target_progress(targets: list[Target], intervals: list[Interval], today: date) -> list[TargetProgress]:
    """Progress today (daily targets) or this week (weekly targets)."""
    return [_progress_for(t, intervals, today) for t in targets]


def _progress_for(target: Target, intervals: list[Interval], today: date) -> TargetProgress:
    if target.kind == "daily_minutes":
        done = minutes_on_day(intervals, target.category_id, today)
    elif target.kind == "weekly_days":
        done = days_with_time_in_week(intervals, target.category_id, today)
    else:
        raise ValueError(f"Unknown target kind: {target.kind}")
    return TargetProgress(target=target, done=done, met=done >= target.value)

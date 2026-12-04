"""KPI calculations for the Dashboard. Pure functions: no database, no web code.

Everything starts from `time_by_day`: each session is split at Stockholm
midnight, and the pieces are added up per (category, day). The other
functions only read that table, so a session that crosses midnight is
counted correctly everywhere.
"""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta

from app.clock import day_bounds_utc, today_in_stockholm
from app.progress import DAYS_IN_WEEK, Interval, overlap, week_start

# (category_id, day) -> time logged in that category on that Stockholm day
TimeByDay = dict[tuple[int, date], timedelta]


# ---------- Days and time ----------


def days_between(first: date, last: date) -> list[date]:
    """Every day from first to last, both included. Empty if last is before first."""
    return [first + timedelta(days=n) for n in range((last - first).days + 1)]


def split_at_midnight(interval: Interval) -> list[tuple[date, timedelta]]:
    """The parts of an interval that fall on each Stockholm calendar day."""
    first = today_in_stockholm(interval.start_utc)
    last = today_in_stockholm(interval.end_utc)
    parts = []
    for day in days_between(first, last):
        day_start, day_end = day_bounds_utc(day)
        part = overlap(interval.start_utc, interval.end_utc, day_start, day_end)
        if part > timedelta(0):
            parts.append((day, part))
    return parts


def time_by_day(intervals: Iterable[Interval]) -> TimeByDay:
    """Add up all intervals per category and per day."""
    totals: TimeByDay = defaultdict(timedelta)
    for interval in intervals:
        for day, part in split_at_midnight(interval):
            totals[(interval.category_id, day)] += part
    return dict(totals)


def whole_minutes(duration: timedelta) -> int:
    """Rounded down to whole minutes."""
    return int(duration.total_seconds() // 60)


def minutes_per_category(by_day: TimeByDay, days: list[date]) -> dict[int, int]:
    """Whole minutes per category over the given days. Categories with no time are left out."""
    wanted = set(days)
    totals: dict[int, timedelta] = defaultdict(timedelta)
    for (category_id, day), duration in by_day.items():
        if day in wanted:
            totals[category_id] += duration
    return {category_id: whole_minutes(total) for category_id, total in totals.items()}


def working_minutes(by_day: TimeByDay, days: list[date]) -> int:
    """Working time over the days: the sum of the per-category minutes, so the rows add up."""
    return sum(minutes_per_category(by_day, days).values())


def format_minutes(minutes: int) -> str:
    """Show a duration as "3 h 10 min", or "40 min" under an hour."""
    hours, rest = divmod(minutes, 60)
    return f"{hours} h {rest:02d} min" if hours else f"{rest} min"


# ---------- Leaked time, ratio and work share ----------


def work_to_leak_ratio(work_minutes: int, leak_minutes: int | None) -> float | None:
    """Working time / leaked time. None (shown as a dash) if leak is missing or zero."""
    if not leak_minutes:
        return None
    return work_minutes / leak_minutes


def work_share(work_minutes: int, leak_minutes: int | None) -> float | None:
    """Working time / (working + leaked), from 0 to 1.

    None (a dash) if leak is missing, or if both are zero.
    """
    if leak_minutes is None or work_minutes + leak_minutes == 0:
        return None
    return work_minutes / (work_minutes + leak_minutes)


@dataclass(frozen=True)
class LeakSummary:
    """Leaked time over a period, and what the ratio and work share can use."""

    leaked_minutes: int | None  # None if no day in the period has an entry
    missing_days: int  # days before today with no entry
    work_minutes_on_leak_days: int  # working time on the days that have an entry


def leak_summary(by_day: TimeByDay, leaks: dict[date, int], days: list[date], today: date) -> LeakSummary:
    """Sum the leak entries over the days.

    Today with no entry is not counted as missing (it is usually entered tomorrow).
    Working time on days without an entry is left out of the ratio and work share.
    """
    entered = [d for d in days if d in leaks]
    return LeakSummary(
        leaked_minutes=sum(leaks[d] for d in entered) if entered else None,
        missing_days=sum(1 for d in days if d not in leaks and d < today),
        work_minutes_on_leak_days=working_minutes(by_day, entered),
    )


# ---------- Streaks ----------


def streak(met: list[bool]) -> tuple[int, int]:
    """(current, best) run of met periods. `met` goes from oldest to newest.

    The newest period is the current day or week. If it is not met yet it does
    not break the streak, because it is not over.
    """
    best = run = 0
    for value in met:
        run = run + 1 if value else 0
        best = max(best, run)
    current = run
    if met and not met[-1]:
        current = _run_ending_at(met[:-1])
    return current, best


def _run_ending_at(met: list[bool]) -> int:
    count = 0
    for value in reversed(met):
        if not value:
            break
        count += 1
    return count


def daily_minutes_met(by_day: TimeByDay, category_id: int, minutes: int, days: list[date]) -> list[bool]:
    """For each day: did the category reach the target's minutes?"""
    return [whole_minutes(by_day.get((category_id, d), timedelta(0))) >= minutes for d in days]


def weeks_between(first: date, last: date) -> list[date]:
    """The Monday of every week from first's week to last's week."""
    monday, last_monday = week_start(first), week_start(last)
    return [monday + timedelta(weeks=n) for n in range((last_monday - monday).days // DAYS_IN_WEEK + 1)]


def weekly_days_met(by_day: TimeByDay, category_id: int, days_needed: int, mondays: list[date]) -> list[bool]:
    """For each week: did the category have time on at least `days_needed` days?"""
    active_days = {day for (cat, day), duration in by_day.items() if cat == category_id and duration > timedelta(0)}
    return [
        sum(1 for d in days_between(monday, monday + timedelta(days=DAYS_IN_WEEK - 1)) if d in active_days)
        >= days_needed
        for monday in mondays
    ]


def check_met(ticked: set[date], days: list[date]) -> list[bool]:
    """For each day: was the daily check ticked?"""
    return [d in ticked for d in days]

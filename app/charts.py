"""Chart data for the Dashboard. Pure functions: no database, no web code.

Like kpis.py, everything starts from a `TimeByDay` table (sessions already
split at Stockholm midnight), so the charts and the KPI numbers always agree.
"""

from dataclasses import dataclass
from datetime import date, timedelta

from app import kpis
from app.progress import DAYS_IN_WEEK, week_start

CHART_WEEKS = 12  # weekly bars and ratio trend
HEATMAP_WEEKS = 26
# Heatmap colour steps, in minutes: under 1 h, 1 to 3 h, 3 to 5 h, 5 h or more.
HEAT_LEVEL_LIMITS = (60, 180, 300)


# ---------- Weeks ----------


def recent_mondays(today: date, count: int) -> list[date]:
    """The Mondays of the last `count` weeks, oldest first, this week last."""
    this_monday = week_start(today)
    return [this_monday - timedelta(weeks=n) for n in range(count - 1, -1, -1)]


def week_days(monday: date, today: date) -> list[date]:
    """The days of the week starting on `monday`, but none after today."""
    sunday = monday + timedelta(days=DAYS_IN_WEEK - 1)
    return kpis.days_between(monday, min(sunday, today))


# ---------- Weekly bars ----------


def weekly_minutes(by_day: kpis.TimeByDay, mondays: list[date], today: date) -> dict[int, list[int]]:
    """Whole minutes per category for each week, in the same order as `mondays`.

    Only categories with time in at least one of the weeks are included.
    """
    per_week = [kpis.minutes_per_category(by_day, week_days(monday, today)) for monday in mondays]
    category_ids = {category_id for week in per_week for category_id in week}
    return {category_id: [week.get(category_id, 0) for week in per_week] for category_id in category_ids}


# ---------- Heatmap ----------


@dataclass(frozen=True)
class HeatDay:
    day: date
    minutes: int  # working time that day, rounded down
    level: int  # 0 (nothing) to 4 (5 h or more)


def heat_level(minutes: int) -> int:
    """0 for no time, then one step per limit passed."""
    if minutes <= 0:
        return 0
    return 1 + sum(1 for limit in HEAT_LEVEL_LIMITS if minutes >= limit)


def heatmap(by_day: kpis.TimeByDay, today: date, weeks: int) -> list[list[HeatDay | None]]:
    """One list per week (oldest first), each with 7 days from Monday to Sunday.

    Days after today are None, so they can be left blank.
    """
    columns = []
    for monday in recent_mondays(today, weeks):
        column: list[HeatDay | None] = []
        for offset in range(DAYS_IN_WEEK):
            day = monday + timedelta(days=offset)
            if day > today:
                column.append(None)
            else:
                minutes = kpis.working_minutes(by_day, [day])
                column.append(HeatDay(day=day, minutes=minutes, level=heat_level(minutes)))
        columns.append(column)
    return columns


# ---------- Ratio trend ----------


def weekly_ratios(
    by_day: kpis.TimeByDay, leaks: dict[date, int], mondays: list[date], today: date
) -> list[float | None]:
    """The work-to-leak ratio of each week, with the same rules as the KPI table.

    None (a gap in the line) when the week has no leak entry or zero leaked time.
    """
    ratios = []
    for monday in mondays:
        summary = kpis.leak_summary(by_day, leaks, week_days(monday, today), today)
        ratios.append(kpis.work_to_leak_ratio(summary.work_minutes_on_leak_days, summary.leaked_minutes))
    return ratios

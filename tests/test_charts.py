from datetime import date, datetime, timedelta, timezone

from app.charts import heat_level, heatmap, recent_mondays, week_days, weekly_minutes, weekly_ratios
from app.kpis import time_by_day
from app.progress import Interval

STUDY, SWEDISH = 1, 3
MONDAY = date(2026, 11, 30)  # Stockholm is UTC+1 in winter
THURSDAY = date(2026, 12, 3)


def utc(*args: int) -> datetime:
    return datetime(*args, tzinfo=timezone.utc)


def interval(category_id: int, start: datetime, minutes: float) -> Interval:
    return Interval(category_id, start, start + timedelta(minutes=minutes))


# ---------- Weeks ----------


def test_recent_mondays_end_with_this_week() -> None:
    assert recent_mondays(THURSDAY, 3) == [date(2026, 11, 16), date(2026, 11, 23), MONDAY]


def test_week_days_stop_at_today() -> None:
    assert week_days(MONDAY, THURSDAY) == [MONDAY + timedelta(days=n) for n in range(4)]
    assert len(week_days(date(2026, 11, 23), THURSDAY)) == 7


# ---------- Weekly bars ----------


def test_weekly_minutes_per_category_and_week() -> None:
    by_day = time_by_day([
        interval(STUDY, utc(2026, 11, 24, 9), 90),  # last week
        interval(STUDY, utc(2026, 12, 1, 9), 30),  # this week
        interval(SWEDISH, utc(2026, 12, 2, 9), 45),
    ])
    mondays = [date(2026, 11, 23), MONDAY]
    assert weekly_minutes(by_day, mondays, THURSDAY) == {STUDY: [90, 30], SWEDISH: [0, 45]}


def test_session_crossing_midnight_into_a_new_week_is_split_between_weeks() -> None:
    # Sunday 23:00 to Monday 01:00 Stockholm time
    by_day = time_by_day([interval(STUDY, utc(2026, 11, 29, 22), 120)])
    assert weekly_minutes(by_day, [date(2026, 11, 23), MONDAY], THURSDAY) == {STUDY: [60, 60]}


def test_weekly_minutes_leaves_out_categories_with_no_time() -> None:
    by_day = time_by_day([interval(STUDY, utc(2026, 10, 1, 9), 60)])  # long before the chart
    assert weekly_minutes(by_day, [MONDAY], THURSDAY) == {}


def test_weekly_minutes_rounds_each_week_down() -> None:
    by_day = time_by_day([interval(STUDY, utc(2026, 12, 1, 9), 29.9), interval(STUDY, utc(2026, 12, 2, 9), 0.5)])
    assert weekly_minutes(by_day, [MONDAY], THURSDAY) == {STUDY: [30]}


# ---------- Heatmap ----------


def test_heat_levels() -> None:
    assert [heat_level(m) for m in (0, 1, 59, 60, 179, 180, 299, 300, 900)] == [0, 1, 1, 2, 2, 3, 3, 4, 4]


def test_heatmap_has_seven_days_per_week_and_blanks_after_today() -> None:
    columns = heatmap({}, THURSDAY, 26)
    assert len(columns) == 26
    assert all(len(column) == 7 for column in columns)
    this_week = columns[-1]
    assert [d.day for d in this_week[:4] if d] == week_days(MONDAY, THURSDAY)
    assert this_week[4:] == [None, None, None]
    assert columns[0][0] is not None and columns[0][0].day == MONDAY - timedelta(weeks=25)


def test_heatmap_adds_up_all_categories_per_day() -> None:
    by_day = time_by_day([interval(STUDY, utc(2026, 12, 1, 9), 100), interval(SWEDISH, utc(2026, 12, 1, 12), 30)])
    tuesday = heatmap(by_day, THURSDAY, 1)[0][1]
    assert tuesday is not None
    assert (tuesday.day, tuesday.minutes, tuesday.level) == (date(2026, 12, 1), 130, 2)


def test_heatmap_counts_a_session_crossing_midnight_on_both_days() -> None:
    # Monday 23:00 to Tuesday 00:30 Stockholm time
    by_day = time_by_day([interval(STUDY, utc(2026, 11, 30, 22), 90)])
    week = heatmap(by_day, THURSDAY, 1)[0]
    assert [d.minutes for d in week[:3] if d] == [60, 30, 0]


# ---------- Ratio trend ----------


def test_weekly_ratio_uses_only_days_with_a_leak_entry() -> None:
    by_day = time_by_day([
        interval(STUDY, utc(2026, 12, 1, 9), 120),  # Tuesday: has a leak entry
        interval(STUDY, utc(2026, 12, 2, 9), 600),  # Wednesday: no entry, left out
    ])
    assert weekly_ratios(by_day, {date(2026, 12, 1): 60}, [MONDAY], THURSDAY) == [2.0]


def test_week_with_missing_or_zero_leak_is_a_gap() -> None:
    by_day = time_by_day([interval(STUDY, utc(2026, 11, 24, 9), 60), interval(STUDY, utc(2026, 12, 1, 9), 60)])
    leaks = {date(2026, 12, 1): 0}  # last week: nothing entered; this week: zero
    assert weekly_ratios(by_day, leaks, [date(2026, 11, 23), MONDAY], THURSDAY) == [None, None]


def test_weekly_ratio_with_leak_but_no_work_is_zero() -> None:
    assert weekly_ratios({}, {date(2026, 12, 1): 30}, [MONDAY], THURSDAY) == [0.0]

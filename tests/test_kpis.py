from datetime import date, datetime, timedelta, timezone

import pytest

from app.kpis import (
    check_met,
    daily_minutes_met,
    days_between,
    format_minutes,
    leak_summary,
    minutes_per_category,
    split_at_midnight,
    streak,
    time_by_day,
    weekly_days_met,
    weeks_between,
    work_share,
    work_to_leak_ratio,
    working_minutes,
)
from app.progress import Interval

STUDY, SWEDISH, GYM = 1, 3, 4
MONDAY = date(2026, 11, 30)  # Stockholm is UTC+1 in winter


def utc(*args: int) -> datetime:
    return datetime(*args, tzinfo=timezone.utc)


def interval(category_id: int, start: datetime, minutes: float) -> Interval:
    return Interval(category_id, start, start + timedelta(minutes=minutes))


def week(monday: date = MONDAY) -> list[date]:
    return days_between(monday, monday + timedelta(days=6))


# ---------- Splitting at midnight ----------


def test_session_crossing_midnight_is_split_at_stockholm_midnight() -> None:
    # 22:30 to 00:30 Stockholm time = 21:30 to 23:30 UTC
    parts = split_at_midnight(interval(STUDY, utc(2026, 11, 30, 21, 30), 120))
    assert parts == [(MONDAY, timedelta(minutes=90)), (date(2026, 12, 1), timedelta(minutes=30))]


def test_session_within_one_day_is_not_split() -> None:
    assert split_at_midnight(interval(STUDY, utc(2026, 11, 30, 9), 45)) == [(MONDAY, timedelta(minutes=45))]


def test_time_by_day_adds_up_per_category_and_day() -> None:
    by_day = time_by_day([
        interval(STUDY, utc(2026, 11, 30, 8), 30),
        interval(STUDY, utc(2026, 11, 30, 12), 15),
        interval(GYM, utc(2026, 11, 30, 21, 30), 120),
    ])
    assert by_day == {
        (STUDY, MONDAY): timedelta(minutes=45),
        (GYM, MONDAY): timedelta(minutes=90),
        (GYM, date(2026, 12, 1)): timedelta(minutes=30),
    }


# ---------- Working time ----------


def test_minutes_per_category_today_and_week_with_midnight_session() -> None:
    by_day = time_by_day([
        interval(STUDY, utc(2026, 11, 30, 21, 30), 120),  # Mon 22:30 to Tue 00:30
        interval(SWEDISH, utc(2026, 12, 1, 9), 40),
    ])
    tuesday = [date(2026, 12, 1)]
    assert minutes_per_category(by_day, tuesday) == {STUDY: 30, SWEDISH: 40}
    assert minutes_per_category(by_day, week()) == {STUDY: 120, SWEDISH: 40}
    assert working_minutes(by_day, tuesday) == 70
    assert working_minutes(by_day, week()) == 160


def test_running_timer_counts_up_to_now() -> None:
    # A running timer comes in as an interval that ends at "now".
    now = utc(2026, 11, 30, 10, 25, 59)
    by_day = time_by_day([Interval(SWEDISH, utc(2026, 11, 30, 9), now)])
    assert working_minutes(by_day, [MONDAY]) == 85  # rounded down


def test_minutes_are_rounded_down_per_category_so_rows_add_up() -> None:
    by_day = time_by_day([interval(STUDY, utc(2026, 11, 30, 8), 10.5), interval(GYM, utc(2026, 11, 30, 9), 10.5)])
    assert minutes_per_category(by_day, [MONDAY]) == {STUDY: 10, GYM: 10}
    assert working_minutes(by_day, [MONDAY]) == 20


def test_no_sessions_means_zero_working_time() -> None:
    assert working_minutes({}, week()) == 0
    assert minutes_per_category({}, week()) == {}


@pytest.mark.parametrize(("minutes", "text"), [(0, "0 min"), (40, "40 min"), (60, "1 h 00 min"), (190, "3 h 10 min")])
def test_format_minutes(minutes: int, text: str) -> None:
    assert format_minutes(minutes) == text


# ---------- Ratio and work share ----------


def test_ratio_and_share_normal_day() -> None:
    assert work_to_leak_ratio(180, 60) == 3
    assert work_share(180, 60) == 0.75


def test_ratio_is_a_dash_when_leak_is_zero_or_missing() -> None:
    assert work_to_leak_ratio(180, 0) is None
    assert work_to_leak_ratio(180, None) is None


def test_share_with_zero_leak_is_full_but_missing_leak_is_a_dash() -> None:
    assert work_share(180, 0) == 1
    assert work_share(180, None) is None


def test_share_is_a_dash_when_both_are_zero() -> None:
    assert work_share(0, 0) is None
    assert work_share(0, 30) == 0


# ---------- Weekly leak summary ----------


def test_weekly_leak_uses_only_days_with_an_entry() -> None:
    # Working time on Mon, Tue and Wed; leak entered only for Mon and Wed.
    by_day = time_by_day([
        interval(STUDY, utc(2026, 11, 30, 8), 60),
        interval(STUDY, utc(2026, 12, 1, 8), 600),
        interval(STUDY, utc(2026, 12, 2, 8), 120),
    ])
    today = date(2026, 12, 3)  # Thursday, no entry yet
    days = days_between(MONDAY, today)
    leaks = {MONDAY: 30, date(2026, 12, 2): 60}
    summary = leak_summary(by_day, leaks, days, today)
    assert summary.leaked_minutes == 90
    assert summary.missing_days == 1  # Tuesday; today does not count
    assert summary.work_minutes_on_leak_days == 180  # Tuesday's 600 is left out
    assert work_to_leak_ratio(summary.work_minutes_on_leak_days, summary.leaked_minutes) == 2


def test_weekly_leak_uses_today_when_it_has_an_entry() -> None:
    by_day = time_by_day([interval(STUDY, utc(2026, 11, 30, 8), 60)])
    summary = leak_summary(by_day, {MONDAY: 20}, [MONDAY], MONDAY)
    assert (summary.leaked_minutes, summary.missing_days, summary.work_minutes_on_leak_days) == (20, 0, 60)


def test_weekly_leak_with_no_entries_is_missing() -> None:
    today = date(2026, 12, 2)
    summary = leak_summary({}, {}, days_between(MONDAY, today), today)
    assert summary.leaked_minutes is None
    assert summary.missing_days == 2
    assert work_to_leak_ratio(summary.work_minutes_on_leak_days, summary.leaked_minutes) is None


def test_weekly_leak_of_zero_is_not_missing() -> None:
    summary = leak_summary({}, {MONDAY: 0}, [MONDAY], date(2026, 12, 1))
    assert summary.leaked_minutes == 0
    assert summary.missing_days == 0


# ---------- Streaks ----------


@pytest.mark.parametrize(
    ("met", "expected"),
    [
        ([], (0, 0)),
        ([True], (1, 1)),
        ([False], (0, 0)),
        ([True, True, True], (3, 3)),
        ([True, True, False], (2, 2)),  # today not met yet: streak not broken
        ([True, False, True, True, False], (2, 2)),
        ([True, True, True, False, True], (1, 3)),  # gap: best stays 3
        ([True, True, True, False, False], (0, 3)),  # yesterday missed: streak over
        ([False, True, True, True, True], (4, 4)),  # best includes the current run
    ],
)
def test_streak(met: list[bool], expected: tuple[int, int]) -> None:
    assert streak(met) == expected


def test_daily_minutes_streak_with_unmet_today() -> None:
    days = days_between(MONDAY, date(2026, 12, 3))
    by_day = time_by_day([
        interval(SWEDISH, utc(2026, 11, 30, 18), 30),
        interval(SWEDISH, utc(2026, 12, 1, 18), 29),  # one minute short
        interval(SWEDISH, utc(2026, 12, 2, 18), 45),
        interval(SWEDISH, utc(2026, 12, 3, 8), 10),  # today, not done yet
    ])
    met = daily_minutes_met(by_day, SWEDISH, 30, days)
    assert met == [True, False, True, False]
    assert streak(met) == (1, 1)


def test_daily_minutes_counts_a_midnight_session_on_both_days() -> None:
    # Mon 23:30 to Tue 00:30 Stockholm: 30 min on each day
    by_day = time_by_day([interval(SWEDISH, utc(2026, 11, 30, 22, 30), 60)])
    assert daily_minutes_met(by_day, SWEDISH, 30, [MONDAY, date(2026, 12, 1)]) == [True, True]


def test_weeks_between_gives_mondays() -> None:
    assert weeks_between(date(2026, 11, 25), date(2026, 12, 3)) == [date(2026, 11, 23), MONDAY]
    assert weeks_between(MONDAY, MONDAY) == [MONDAY]


def test_weekly_days_streak() -> None:
    previous = date(2026, 11, 23)
    sessions = [interval(GYM, utc(2026, 11, 23 + n, 17), 60) for n in range(4)]  # 4 days last week
    sessions += [interval(GYM, utc(2026, 11, 30, 17), 60), interval(GYM, utc(2026, 12, 1, 17), 60)]  # 2 days so far
    met = weekly_days_met(time_by_day(sessions), GYM, 4, [previous, MONDAY])
    assert met == [True, False]
    assert streak(met) == (1, 1)  # this week is not over, so the streak holds


def test_weekly_days_counts_days_not_sessions() -> None:
    sessions = [interval(GYM, utc(2026, 11, 30, h), 30) for h in (8, 12, 17)]  # 3 sessions, 1 day
    assert weekly_days_met(time_by_day(sessions), GYM, 2, [MONDAY]) == [False]


def test_check_streak() -> None:
    days = days_between(MONDAY, date(2026, 12, 4))
    ticked = {MONDAY, date(2026, 12, 2), date(2026, 12, 3)}
    assert streak(check_met(ticked, days)) == (2, 2)

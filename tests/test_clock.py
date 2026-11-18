from datetime import date, datetime, timedelta, timezone

from app.clock import day_bounds_utc, from_db, stockholm_local_to_utc, to_db, today_in_stockholm


def utc(*args: int) -> datetime:
    return datetime(*args, tzinfo=timezone.utc)


def test_late_evening_utc_is_already_tomorrow_in_stockholm() -> None:
    # 23:30 UTC on 16 November is 00:30 on 17 November in Stockholm (UTC+1 in winter).
    moment = datetime(2026, 11, 16, 23, 30, tzinfo=timezone.utc)
    assert today_in_stockholm(moment) == date(2026, 11, 17)


def test_day_bounds_in_winter() -> None:
    # Stockholm midnight is 23:00 UTC the evening before.
    assert day_bounds_utc(date(2026, 11, 18)) == (utc(2026, 11, 17, 23), utc(2026, 11, 18, 23))


def test_day_bounds_on_daylight_saving_day_is_23_hours() -> None:
    start, end = day_bounds_utc(date(2027, 3, 28))  # clocks go forward
    assert end - start == timedelta(hours=23)


def test_stockholm_local_to_utc_in_summer() -> None:
    # Summer time is UTC+2.
    assert stockholm_local_to_utc(datetime(2026, 7, 1, 14, 0)) == utc(2026, 7, 1, 12, 0)


def test_db_format_round_trip_drops_fractions_of_a_second() -> None:
    moment = datetime(2026, 11, 18, 9, 30, 15, 123456, tzinfo=timezone.utc)
    text = to_db(moment)
    assert text == "2026-11-18T09:30:15+00:00"
    assert from_db(text) == moment.replace(microsecond=0)

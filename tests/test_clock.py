from datetime import date, datetime, timezone

from app.clock import today_in_stockholm


def test_late_evening_utc_is_already_tomorrow_in_stockholm() -> None:
    # 23:30 UTC on 16 November is 00:30 on 17 November in Stockholm (UTC+1 in winter).
    moment = datetime(2026, 11, 16, 23, 30, tzinfo=timezone.utc)
    assert today_in_stockholm(moment) == date(2026, 11, 17)

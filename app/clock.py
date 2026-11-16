"""Time helpers. Plain Python, no web code, so they are easy to test."""

from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

STOCKHOLM = ZoneInfo("Europe/Stockholm")


def now_utc() -> datetime:
    """The current time in UTC."""
    return datetime.now(timezone.utc)


def today_in_stockholm(moment_utc: datetime) -> date:
    """The calendar date in Stockholm at the given UTC moment."""
    return moment_utc.astimezone(STOCKHOLM).date()

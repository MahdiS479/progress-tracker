"""Time helpers. Plain Python, no web code, so they are easy to test.

Rule: everything is stored in UTC and shown in Stockholm time.
"""

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

STOCKHOLM = ZoneInfo("Europe/Stockholm")


def now_utc() -> datetime:
    """The current time in UTC, to the whole second."""
    return datetime.now(timezone.utc).replace(microsecond=0)


def today_in_stockholm(moment_utc: datetime) -> date:
    """The calendar date in Stockholm at the given UTC moment."""
    return moment_utc.astimezone(STOCKHOLM).date()


def to_stockholm(moment_utc: datetime) -> datetime:
    """The same moment, expressed in Stockholm time."""
    return moment_utc.astimezone(STOCKHOLM)


def stockholm_local_to_utc(local: datetime) -> datetime:
    """Turn a Stockholm wall-clock time with no timezone (e.g. from a form) into UTC."""
    return local.replace(tzinfo=STOCKHOLM).astimezone(timezone.utc)


def day_bounds_utc(day: date) -> tuple[datetime, datetime]:
    """The UTC start and end of a Stockholm calendar day (end is exclusive).

    Usually 24 hours long, but 23 or 25 hours on daylight saving days.
    """
    start = datetime.combine(day, time(), tzinfo=STOCKHOLM)
    end = datetime.combine(day + timedelta(days=1), time(), tzinfo=STOCKHOLM)
    return start.astimezone(timezone.utc), end.astimezone(timezone.utc)


def to_db(moment: datetime) -> str:
    """Format a moment for storage: UTC, whole seconds, e.g. 2026-11-18T09:30:00+00:00."""
    return moment.astimezone(timezone.utc).replace(microsecond=0).isoformat()


def from_db(text: str) -> datetime:
    """Read a stored timestamp back into a timezone-aware datetime."""
    return datetime.fromisoformat(text)

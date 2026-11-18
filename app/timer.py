"""Timer rules. Pure functions: no database, no web code."""

from datetime import datetime, timedelta

STILL_RUNNING_CHECK_AFTER = timedelta(hours=4)


def elapsed(start_utc: datetime, now_utc: datetime) -> timedelta:
    """How long a timer has been running. Never negative."""
    return max(now_utc - start_utc, timedelta(0))


def needs_still_running_check(
    start_utc: datetime, now_utc: datetime, already_confirmed: bool
) -> bool:
    """True if the app should ask "is this timer still running?".

    Asked once a timer has run for more than 4 hours, unless I already said yes.
    """
    if already_confirmed:
        return False
    return elapsed(start_utc, now_utc) > STILL_RUNNING_CHECK_AFTER


def format_duration(duration: timedelta) -> str:
    """Format as H:MM:SS, e.g. 1:05:09."""
    total_seconds = int(duration.total_seconds())
    hours, rest = divmod(total_seconds, 3600)
    minutes, seconds = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{seconds:02d}"

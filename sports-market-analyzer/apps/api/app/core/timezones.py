"""Timezone and snapshot-freshness helpers with explicit aware-datetime handling."""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

BUCHAREST = ZoneInfo("Europe/Bucharest")


def _aware(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("datetime must include timezone information")
    return value


def to_utc(value: datetime) -> datetime:
    """Convert an aware datetime to UTC."""
    return _aware(value).astimezone(UTC)


def to_bucharest(value: datetime) -> datetime:
    """Convert an aware datetime to Europe/Bucharest."""
    return _aware(value).astimezone(BUCHAREST)


def bucharest_to_utc(value: datetime) -> datetime:
    """Interpret an aware Bucharest datetime and convert it to UTC."""
    aware = _aware(value)
    if aware.tzinfo != BUCHAREST:
        raise ValueError("datetime must use Europe/Bucharest timezone")
    return aware.astimezone(UTC)


def local_day_bounds_utc(value: datetime, timezone: ZoneInfo) -> tuple[datetime, datetime]:
    """Return half-open UTC bounds for the local calendar day containing value."""
    local_date = _aware(value).astimezone(timezone).date()
    start = datetime.combine(local_date, time.min, timezone)
    next_date = local_date + timedelta(days=1)
    end = datetime.combine(next_date, time.min, timezone)
    return start.astimezone(UTC), end.astimezone(UTC)


def bucharest_day_bounds_utc(now: datetime | None = None) -> tuple[datetime, datetime]:
    """Return DST-safe UTC bounds for the current Europe/Bucharest calendar day."""
    return local_day_bounds_utc(now or datetime.now(UTC), BUCHAREST)


def bucharest_midnight(day: date) -> datetime:
    """Return an aware Europe/Bucharest midnight for a calendar date."""
    return datetime.combine(day, time.min, BUCHAREST)


def snapshot_age_seconds(*, now: datetime, provider_timestamp: datetime) -> float:
    """Return non-negative snapshot age, clamping future provider timestamps to zero."""
    return max(0.0, (to_utc(now) - to_utc(provider_timestamp)).total_seconds())


def is_stale_snapshot(
    *, now: datetime, provider_timestamp: datetime, max_age_seconds: float
) -> bool:
    """Use the existing strict boundary: exactly max age remains fresh."""
    if max_age_seconds < 0:
        raise ValueError("max_age_seconds must be non-negative")
    return snapshot_age_seconds(now=now, provider_timestamp=provider_timestamp) > max_age_seconds

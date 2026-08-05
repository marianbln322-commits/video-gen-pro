from datetime import UTC, datetime, timedelta

import pytest

from app.core.timezones import (
    BUCHAREST,
    bucharest_day_bounds_utc,
    bucharest_to_utc,
    is_stale_snapshot,
    snapshot_age_seconds,
    to_bucharest,
    to_utc,
)


def test_utc_bucharest_round_trip() -> None:
    utc_value = datetime(2024, 7, 1, 12, 30, tzinfo=UTC)
    local = to_bucharest(utc_value)

    assert local == datetime(2024, 7, 1, 15, 30, tzinfo=BUCHAREST)
    assert bucharest_to_utc(local) == utc_value
    assert to_utc(local) == utc_value


def test_bucharest_day_bounds_are_dst_safe_for_spring_forward() -> None:
    start, end = bucharest_day_bounds_utc(datetime(2024, 3, 31, 12, tzinfo=UTC))

    assert start == datetime(2024, 3, 30, 22, tzinfo=UTC)
    assert end == datetime(2024, 3, 31, 21, tzinfo=UTC)
    assert end - start == timedelta(hours=23)


def test_bucharest_day_bounds_are_dst_safe_for_fall_back() -> None:
    start, end = bucharest_day_bounds_utc(datetime(2024, 10, 27, 12, tzinfo=UTC))

    assert start == datetime(2024, 10, 26, 21, tzinfo=UTC)
    assert end == datetime(2024, 10, 27, 22, tzinfo=UTC)
    assert end - start == timedelta(hours=25)


def test_stale_boundary_and_future_timestamp() -> None:
    now = datetime(2025, 1, 1, 12, tzinfo=UTC)

    assert not is_stale_snapshot(
        now=now, provider_timestamp=now - timedelta(seconds=600), max_age_seconds=600
    )
    assert is_stale_snapshot(
        now=now,
        provider_timestamp=now - timedelta(seconds=600, microseconds=1),
        max_age_seconds=600,
    )
    assert snapshot_age_seconds(now=now, provider_timestamp=now + timedelta(minutes=1)) == 0


def test_naive_datetimes_are_rejected() -> None:
    with pytest.raises(ValueError, match="timezone"):
        to_bucharest(datetime(2025, 1, 1))

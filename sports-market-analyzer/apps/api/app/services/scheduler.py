"""Adaptive provider polling policy."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ProviderHealth
from app.providers.base import OddsProvider
from app.services.collection import CollectionSummary, collect_provider, poll_interval_seconds


def collect_if_due(
    session: Session, provider: OddsProvider, *, now: datetime | None = None
) -> CollectionSummary | None:
    current = (now or datetime.now(UTC)).astimezone(UTC)
    health = session.scalar(select(ProviderHealth).where(ProviderHealth.provider == provider.name))
    interval = poll_interval_seconds(session, now=current)
    due_at = health.next_due_at if health is not None else None
    if due_at is not None and due_at > current:
        return None
    capabilities = provider.capabilities
    if capabilities.quota_requests is not None and health is not None:
        if health.quota_reset_at is not None and health.quota_reset_at <= current:
            health.quota_remaining = capabilities.quota_requests
            health.quota_reset_at = (
                current + timedelta(seconds=capabilities.quota_window_seconds)
                if capabilities.quota_window_seconds is not None
                else None
            )
            session.commit()
        if health.quota_remaining == 0:
            return None
    summary = collect_provider(session, provider, now=current)
    health = session.scalar(select(ProviderHealth).where(ProviderHealth.provider == provider.name))
    if health is not None:
        next_due = current + timedelta(seconds=interval)
        if health.quota_remaining == 0 and health.quota_reset_at is not None:
            next_due = max(next_due, health.quota_reset_at)
        health.next_due_at = next_due
        session.commit()
    return summary

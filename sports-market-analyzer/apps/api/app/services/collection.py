"""Provider collection and canonical persistence."""

import logging
import time
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models import (
    Bookmaker,
    CollectionRun,
    Competition,
    Event,
    Market,
    OddsSnapshot,
    Participant,
    ProviderHealth,
    ProviderMapping,
    Selection,
    Sport,
)
from app.providers.base import OddsProvider
from app.providers.dto import EventDTO
from app.services.quote_identity import (
    normalized_decimal_odds,
    quote_changed,
    quote_fingerprint,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class CollectionSummary:
    run_id: str
    provider: str
    bucket_at: datetime
    status: str
    events: int
    snapshots_inserted: int
    snapshots_refreshed: int
    idempotent_replay: bool = False


def _canonical_key(value: str) -> str:
    return "-".join(value.casefold().replace("/", " ").split())


def _one_or_create(session: Session, model: type, defaults: dict, **filters):
    instance = session.scalar(select(model).filter_by(**filters))
    if instance is None:
        instance = model(**filters, **defaults)
        session.add(instance)
        session.flush()
    return instance


def _mapping(
    session: Session,
    *,
    provider: str,
    entity_type: str,
    provider_entity_id: str,
    canonical_entity_id,
    confidence: float,
) -> None:
    item = session.scalar(
        select(ProviderMapping).filter_by(
            provider=provider,
            entity_type=entity_type,
            provider_entity_id=provider_entity_id,
        )
    )
    if item is None:
        session.add(
            ProviderMapping(
                provider=provider,
                entity_type=entity_type,
                provider_entity_id=provider_entity_id,
                canonical_entity_id=canonical_entity_id,
                confidence=Decimal(str(confidence)),
                mapping_method="provider_exact",
            )
        )
    else:
        item.canonical_entity_id = canonical_entity_id
        item.confidence = Decimal(str(confidence))


def _health(session: Session, provider: str) -> ProviderHealth:
    return _one_or_create(
        session,
        ProviderHealth,
        {"status": "unknown", "consecutive_failures": 0, "capability_json": {}},
        provider=provider,
    )


def _persist_event(
    session: Session,
    provider: str,
    event_dto: EventDTO,
    run: CollectionRun,
    observed_at: datetime,
) -> tuple[int, int]:
    sport = _one_or_create(
        session,
        Sport,
        {"name": event_dto.sport_name, "is_active": True},
        key=event_dto.sport_key,
    )
    sport.name = event_dto.sport_name
    _mapping(
        session,
        provider=provider,
        entity_type="sport",
        provider_entity_id=event_dto.sport_key,
        canonical_entity_id=sport.id,
        confidence=event_dto.mapping_confidence,
    )
    competition_key = _canonical_key(event_dto.competition.name)
    competition = _one_or_create(
        session,
        Competition,
        {
            "name": event_dto.competition.name,
            "country_code": event_dto.competition.country_code,
            "priority": event_dto.competition.priority,
        },
        sport_id=sport.id,
        canonical_key=competition_key,
    )
    _mapping(
        session,
        provider=provider,
        entity_type="competition",
        provider_entity_id=event_dto.competition.provider_id,
        canonical_entity_id=competition.id,
        confidence=event_dto.competition.mapping_confidence,
    )

    participants: dict[str, Participant] = {}
    for participant_dto in event_dto.participants:
        participant = _one_or_create(
            session,
            Participant,
            {"name": participant_dto.name},
            sport_id=sport.id,
            canonical_key=_canonical_key(participant_dto.name),
        )
        participant.name = participant_dto.name
        participants[participant_dto.provider_id] = participant
        _mapping(
            session,
            provider=provider,
            entity_type="participant",
            provider_entity_id=participant_dto.provider_id,
            canonical_entity_id=participant.id,
            confidence=participant_dto.mapping_confidence,
        )

    home = next((item for item in event_dto.participants if item.role == "home"), None)
    away = next((item for item in event_dto.participants if item.role == "away"), None)
    home_model = participants.get(home.provider_id) if home else None
    away_model = participants.get(away.provider_id) if away else None
    participant_key = "|".join(sorted(item.canonical_key for item in participants.values()))
    start_bucket = int(event_dto.starts_at.timestamp()) // 900
    event_key = f"{event_dto.sport_key}|{competition_key}|{participant_key}|{start_bucket}"
    existing_mapping = session.scalar(
        select(ProviderMapping).filter_by(
            provider=provider,
            entity_type="event",
            provider_entity_id=event_dto.provider_id,
        )
    )
    event = session.get(Event, existing_mapping.canonical_entity_id) if existing_mapping else None
    if event is None:
        event = _one_or_create(
            session,
            Event,
            {
                "sport_id": sport.id,
                "competition_id": competition.id,
                "home_participant_id": home_model.id if home_model else None,
                "away_participant_id": away_model.id if away_model else None,
                "name": " vs ".join(item.name for item in event_dto.participants[:2]),
                "starts_at": event_dto.starts_at,
                "status": event_dto.status.value,
                "mapping_confidence": Decimal(str(event_dto.mapping_confidence)),
                "provider_timestamp": event_dto.provider_timestamp,
                "metadata_json": event_dto.metadata,
            },
            canonical_key=event_key,
        )
    event.canonical_key = event_key
    event.sport_id = sport.id
    event.competition_id = competition.id
    event.home_participant_id = home_model.id if home_model else None
    event.away_participant_id = away_model.id if away_model else None
    event.name = " vs ".join(item.name for item in event_dto.participants[:2])
    event.starts_at = event_dto.starts_at
    event.status = event_dto.status.value
    event.mapping_confidence = Decimal(str(event_dto.mapping_confidence))
    event.provider_timestamp = event_dto.provider_timestamp
    event.metadata_json = event_dto.metadata
    _mapping(
        session,
        provider=provider,
        entity_type="event",
        provider_entity_id=event_dto.provider_id,
        canonical_entity_id=event.id,
        confidence=event_dto.mapping_confidence,
    )

    inserted = refreshed = 0
    for bookmaker_dto in event_dto.bookmakers:
        bookmaker_mapping = session.scalar(
            select(ProviderMapping).filter_by(
                provider=provider,
                entity_type="bookmaker",
                provider_entity_id=bookmaker_dto.provider_id,
            )
        )
        bookmaker = (
            session.get(Bookmaker, bookmaker_mapping.canonical_entity_id)
            if bookmaker_mapping
            else None
        )
        if bookmaker is None:
            bookmaker = _one_or_create(
                session,
                Bookmaker,
                {"name": bookmaker_dto.name, "is_active": True},
                canonical_key=_canonical_key(bookmaker_dto.name),
            )
        bookmaker.name = bookmaker_dto.name
        bookmaker.is_active = True
        _mapping(
            session,
            provider=provider,
            entity_type="bookmaker",
            provider_entity_id=bookmaker_dto.provider_id,
            canonical_entity_id=bookmaker.id,
            confidence=1.0,
        )
        for market_dto in bookmaker_dto.markets:
            market = _one_or_create(
                session,
                Market,
                {
                    "event_id": event.id,
                    "bookmaker_id": bookmaker.id,
                    "market_type": market_dto.market_type.value,
                    "period": market_dto.period.value,
                    "settlement_scope": market_dto.settlement_scope.value,
                    "line": market_dto.line,
                    "metadata_json": market_dto.metadata,
                },
                provider=provider,
                provider_market_id=market_dto.provider_id,
            )
            market.event_id = event.id
            market.bookmaker_id = bookmaker.id
            market.market_type = market_dto.market_type.value
            market.period = market_dto.period.value
            market.settlement_scope = market_dto.settlement_scope.value
            market.line = market_dto.line
            market.metadata_json = market_dto.metadata
            _mapping(
                session,
                provider=provider,
                entity_type="market",
                provider_entity_id=market_dto.provider_id,
                canonical_entity_id=market.id,
                confidence=event_dto.mapping_confidence,
            )
            for selection_dto in market_dto.selections:
                participant = participants.get(selection_dto.participant_provider_id or "")
                selection = _one_or_create(
                    session,
                    Selection,
                    {
                        "market_id": market.id,
                        "participant_id": participant.id if participant else None,
                        "key": selection_dto.key,
                        "name": selection_dto.name,
                        "metadata_json": selection_dto.metadata,
                    },
                    provider=provider,
                    provider_selection_id=selection_dto.provider_id,
                )
                selection.market_id = market.id
                selection.participant_id = participant.id if participant else None
                selection.key = selection_dto.key
                selection.name = selection_dto.name
                selection.metadata_json = selection_dto.metadata
                _mapping(
                    session,
                    provider=provider,
                    entity_type="selection",
                    provider_entity_id=selection_dto.provider_id,
                    canonical_entity_id=selection.id,
                    confidence=event_dto.mapping_confidence,
                )
                decimal_odds = normalized_decimal_odds(selection_dto.decimal_odds)
                fingerprint = quote_fingerprint(decimal_odds, market_dto.suspended)
                latest = session.scalar(
                    select(OddsSnapshot)
                    .where(OddsSnapshot.selection_id == selection.id)
                    .order_by(OddsSnapshot.last_seen_at.desc())
                    .limit(1)
                )
                if latest is not None and not quote_changed(
                    latest.fingerprint, decimal_odds, market_dto.suspended
                ):
                    latest.last_seen_at = observed_at
                    latest.provider_timestamp = event_dto.provider_timestamp
                    refreshed += 1
                else:
                    session.add(
                        OddsSnapshot(
                            selection_id=selection.id,
                            collection_run_id=run.id,
                            decimal_odds=decimal_odds,
                            suspended=market_dto.suspended,
                            fingerprint=fingerprint,
                            provider_timestamp=event_dto.provider_timestamp,
                            first_seen_at=observed_at,
                            last_seen_at=observed_at,
                        )
                    )
                    inserted += 1
    return inserted, refreshed


def collect_provider(
    session: Session,
    provider: OddsProvider,
    *,
    now: datetime | None = None,
) -> CollectionSummary:
    """Collect a payload exactly once per provider five-minute payload bucket."""
    started_at = (now or datetime.now(UTC)).astimezone(UTC)
    started_clock = time.monotonic()
    payload = provider.collect(now=started_at)
    bucket_at = payload.generated_at
    existing = session.scalar(
        select(CollectionRun).filter_by(provider=provider.name, bucket_at=bucket_at)
    )
    if existing is not None and existing.status in {"completed", "running"}:
        return CollectionSummary(
            run_id=str(existing.id),
            provider=provider.name,
            bucket_at=bucket_at,
            status=existing.status,
            events=existing.event_count,
            snapshots_inserted=existing.snapshot_insert_count,
            snapshots_refreshed=existing.snapshot_refresh_count,
            idempotent_replay=True,
        )

    if existing is None:
        claim_id = uuid.uuid4()
        claimed_id = session.execute(
            pg_insert(CollectionRun)
            .values(
                id=claim_id,
                provider=provider.name,
                bucket_at=bucket_at,
                started_at=started_at,
                status="running",
                event_count=0,
                snapshot_insert_count=0,
                snapshot_refresh_count=0,
                created_at=started_at,
                updated_at=started_at,
            )
            .on_conflict_do_nothing(index_elements=["provider", "bucket_at"])
            .returning(CollectionRun.id)
        ).scalar_one_or_none()
        if claimed_id is None:
            concurrent = session.scalar(
                select(CollectionRun).filter_by(provider=provider.name, bucket_at=bucket_at)
            )
            if concurrent is None:
                raise RuntimeError("collection bucket claim was lost")
            return CollectionSummary(
                run_id=str(concurrent.id),
                provider=provider.name,
                bucket_at=bucket_at,
                status=concurrent.status,
                events=concurrent.event_count,
                snapshots_inserted=concurrent.snapshot_insert_count,
                snapshots_refreshed=concurrent.snapshot_refresh_count,
                idempotent_replay=True,
            )
        existing = session.get(CollectionRun, claimed_id)

    health = _health(session, provider.name)
    health.last_attempt_at = started_at
    run = existing
    if run is None:
        raise RuntimeError("collection run claim could not be loaded")
    run.status = "running"
    run.started_at = started_at
    run.error_message = None
    session.flush()

    try:
        inserted = refreshed = accepted_events = 0
        for event in payload.events:
            if event.provider_timestamp is None:
                continue
            new_count, refresh_count = _persist_event(
                session, provider.name, event, run, started_at
            )
            inserted += new_count
            refreshed += refresh_count
            accepted_events += 1
        completed_at = datetime.now(UTC)
        run.status = "completed"
        run.completed_at = completed_at
        run.event_count = accepted_events
        run.snapshot_insert_count = inserted
        run.snapshot_refresh_count = refreshed
        health.status = "healthy"
        health.last_success_at = completed_at
        health.last_payload_at = payload.generated_at
        health.consecutive_failures = 0
        health.last_error = None
        health.latency_ms = round((time.monotonic() - started_clock) * 1000)
        quota_limit = payload.capabilities.quota_requests
        quota_window = payload.capabilities.quota_window_seconds
        if quota_limit is None:
            health.quota_remaining = None
            health.quota_reset_at = None
        else:
            quota_expired = health.quota_reset_at is None or health.quota_reset_at <= completed_at
            available = quota_limit if quota_expired else health.quota_remaining
            if available is None:
                available = quota_limit
            health.quota_remaining = max(0, available - 1)
            if quota_expired and quota_window is not None:
                health.quota_reset_at = completed_at + timedelta(seconds=quota_window)
        health.capability_json = payload.capabilities.model_dump(mode="json")
        session.commit()
        logger.info(
            "provider collection completed",
            extra={
                "context": {
                    "provider": provider.name,
                    "events": accepted_events,
                    "snapshots_inserted": inserted,
                    "snapshots_refreshed": refreshed,
                }
            },
        )
        return CollectionSummary(
            run_id=str(run.id),
            provider=provider.name,
            bucket_at=bucket_at,
            status=run.status,
            events=accepted_events,
            snapshots_inserted=inserted,
            snapshots_refreshed=refreshed,
        )
    except Exception as exc:
        session.rollback()
        failed_health = _health(session, provider.name)
        failed_health.status = "degraded"
        failed_health.last_attempt_at = started_at
        failed_health.consecutive_failures += 1
        failed_health.last_error = str(exc)[:1000]
        failed_run = session.scalar(
            select(CollectionRun).filter_by(provider=provider.name, bucket_at=bucket_at)
        )
        if failed_run is None:
            failed_run = CollectionRun(
                provider=provider.name,
                bucket_at=bucket_at,
                started_at=started_at,
                status="failed",
            )
            session.add(failed_run)
        failed_run.status = "failed"
        failed_run.completed_at = datetime.now(UTC)
        failed_run.error_message = str(exc)[:1000]
        session.commit()
        logger.exception(
            "provider collection failed",
            extra={"context": {"provider": provider.name}},
        )
        raise


def poll_interval_seconds(session: Session, *, now: datetime | None = None) -> int:
    from app.core.config import get_settings

    settings = get_settings()
    current = now or datetime.now(UTC)
    next_start = session.scalar(
        select(Event.starts_at)
        .where(Event.status == "upcoming", Event.starts_at > current)
        .order_by(Event.starts_at)
        .limit(1)
    )
    if next_start is None:
        return settings.default_poll_seconds
    until_start = next_start - current
    if until_start <= timedelta(minutes=30):
        return settings.imminent_event_poll_seconds
    if until_start <= timedelta(hours=2):
        return settings.near_event_poll_seconds
    return settings.default_poll_seconds

"""Read models for dashboard and public API endpoints."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import and_, distinct, func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.timezones import local_day_bounds_utc
from app.models import (
    AnalysisResult,
    Bookmaker,
    Competition,
    Event,
    Market,
    OddsSnapshot,
    Opportunity,
    ProviderHealth,
    Selection,
    Sport,
)
from app.providers.registry import get_active_provider


def dashboard(session: Session) -> dict:
    now = datetime.now(UTC)
    provider_name = get_active_provider().name
    health = session.scalar(
        select(ProviderHealth).where(ProviderHealth.provider == provider_name)
    )
    return {
        "upcoming_events": session.scalar(
            select(func.count())
            .select_from(Event)
            .where(Event.status == "upcoming", Event.starts_at > now)
        )
        or 0,
        "active_opportunities": session.scalar(
            select(func.count())
            .select_from(Opportunity)
            .where(Opportunity.status == "active", Opportunity.expires_at > now)
        )
        or 0,
        "sports": session.scalar(select(func.count()).select_from(Sport)) or 0,
        "competitions": session.scalar(select(func.count()).select_from(Competition)) or 0,
        "bookmakers": session.scalar(
            select(func.count())
            .select_from(Bookmaker)
            .where(Bookmaker.is_active.is_(True))
        )
        or 0,
        "latest_provider_update": health.last_payload_at if health else None,
        "provider_status": health.status if health else "not_collected",
    }


def _window_bounds(window: str) -> tuple[datetime, datetime]:
    settings = get_settings()
    now = datetime.now(UTC)
    if window == "next_24h":
        return now, now + timedelta(hours=24)
    return local_day_bounds_utc(now, settings.timezone)


def list_events(session: Session, *, window: str, sport: str | None) -> list[dict]:
    start, end = _window_bounds(window)
    statement = (
        select(Event, Sport.name, Competition.name)
        .join(Sport, Sport.id == Event.sport_id)
        .join(Competition, Competition.id == Event.competition_id)
        .where(
            Event.starts_at >= max(start, datetime.now(UTC)),
            Event.starts_at < end,
            Event.status == "upcoming",
        )
        .order_by(Event.starts_at)
    )
    if sport:
        statement = statement.where(Sport.key == sport.casefold())
    events = session.execute(statement).all()
    result = []
    for event, sport_name, competition_name in events:
        aggregates = session.execute(
            select(
                func.count(distinct(Market.bookmaker_id)),
                func.array_agg(distinct(Market.market_type)),
                func.max(OddsSnapshot.provider_timestamp),
            )
            .select_from(Market)
            .join(Selection, Selection.market_id == Market.id)
            .join(OddsSnapshot, OddsSnapshot.selection_id == Selection.id)
            .where(Market.event_id == event.id)
        ).one()
        result.append(
            {
                "id": event.id,
                "sport": sport_name,
                "competition": competition_name,
                "name": event.name,
                "starts_at": event.starts_at,
                "status": event.status,
                "mapping_confidence": event.mapping_confidence,
                "bookmaker_count": aggregates[0] or 0,
                "market_types": sorted(aggregates[1] or []),
                "last_update": aggregates[2],
            }
        )
    return result


def _latest_snapshots_subquery():
    return (
        select(
            OddsSnapshot.selection_id.label("selection_id"),
            func.max(OddsSnapshot.last_seen_at).label("last_seen_at"),
        )
        .group_by(OddsSnapshot.selection_id)
        .subquery()
    )


def event_detail(session: Session, event_id: UUID) -> dict:
    base = session.execute(
        select(Event, Sport.name, Competition.name)
        .join(Sport, Sport.id == Event.sport_id)
        .join(Competition, Competition.id == Event.competition_id)
        .where(Event.id == event_id)
    ).one_or_none()
    if base is None:
        raise HTTPException(status_code=404, detail="Event not found")
    event, sport_name, competition_name = base
    latest = _latest_snapshots_subquery()
    rows = session.execute(
        select(Market, Bookmaker.name, Selection, OddsSnapshot)
        .join(Bookmaker, Bookmaker.id == Market.bookmaker_id)
        .join(Selection, Selection.market_id == Market.id)
        .join(latest, latest.c.selection_id == Selection.id)
        .join(
            OddsSnapshot,
            and_(
                OddsSnapshot.selection_id == latest.c.selection_id,
                OddsSnapshot.last_seen_at == latest.c.last_seen_at,
            ),
        )
        .where(Market.event_id == event.id)
        .order_by(Market.market_type, Bookmaker.name, Selection.key)
    ).all()
    markets: dict[UUID, dict] = {}
    market_types: set[str] = set()
    bookmaker_ids: set[UUID] = set()
    providers: set[str] = set()
    last_update = None
    for market, bookmaker_name, selection, snapshot in rows:
        providers.add(market.provider)
        market_types.add(market.market_type)
        bookmaker_ids.add(market.bookmaker_id)
        last_update = (
            max(last_update, snapshot.provider_timestamp)
            if last_update
            else snapshot.provider_timestamp
        )
        item = markets.setdefault(
            market.id,
            {
                "id": market.id,
                "bookmaker": bookmaker_name,
                "market_type": market.market_type,
                "period": market.period,
                "settlement_scope": market.settlement_scope,
                "line": market.line,
                "metadata": market.metadata_json,
                "selections": [],
            },
        )
        item["selections"].append(
            {
                "bookmaker": bookmaker_name,
                "selection_id": selection.id,
                "selection": selection.name,
                "selection_key": selection.key,
                "decimal_odds": snapshot.decimal_odds,
                "suspended": snapshot.suspended,
                "provider_timestamp": snapshot.provider_timestamp,
                "last_seen_at": snapshot.last_seen_at,
            }
        )
    return {
        "id": event.id,
        "sport": sport_name,
        "competition": competition_name,
        "name": event.name,
        "starts_at": event.starts_at,
        "status": event.status,
        "mapping_confidence": event.mapping_confidence,
        "bookmaker_count": len(bookmaker_ids),
        "market_types": sorted(market_types),
        "last_update": last_update,
        "providers": sorted(providers),
        "metadata": event.metadata_json,
        "markets": list(markets.values()),
    }


def opportunities(session: Session) -> list[dict]:
    now = datetime.now(UTC)
    rows = session.execute(
        select(
            Opportunity,
            AnalysisResult,
            OddsSnapshot,
            Selection,
            Market,
            Bookmaker,
            Event,
            Sport.name,
            Competition.name,
        )
        .join(AnalysisResult, AnalysisResult.id == Opportunity.analysis_result_id)
        .join(OddsSnapshot, OddsSnapshot.id == Opportunity.odds_snapshot_id)
        .join(Selection, Selection.id == Opportunity.selection_id)
        .join(Market, Market.id == Selection.market_id)
        .join(Bookmaker, Bookmaker.id == Market.bookmaker_id)
        .join(Event, Event.id == Opportunity.event_id)
        .join(Sport, Sport.id == Event.sport_id)
        .join(Competition, Competition.id == Event.competition_id)
        .where(Opportunity.status == "active", Opportunity.expires_at > now)
        .order_by(AnalysisResult.score.desc())
    ).all()
    return [
        {
            "id": opportunity.id,
            "event_id": event.id,
            "event": event.name,
            "sport": sport_name,
            "competition": competition_name,
            "starts_at": event.starts_at,
            "bookmaker": bookmaker.name,
            "market_type": market.market_type,
            "selection": selection.name,
            "decimal_odds": snapshot.decimal_odds,
            "consensus_probability": analysis.consensus_probability,
            "expected_value": analysis.expected_value,
            "edge": analysis.edge,
            "score": analysis.score,
            "score_components": analysis.score_components,
            "review_required": opportunity.review_required,
            "last_seen_at": snapshot.last_seen_at,
        }
        for (
            opportunity,
            analysis,
            snapshot,
            selection,
            market,
            bookmaker,
            event,
            sport_name,
            competition_name,
        ) in rows
    ]


def provider_coverage(session: Session) -> dict:
    provider = get_active_provider()
    provider_name = provider.name
    capabilities = provider.capabilities.model_dump(mode="json")
    health = session.scalar(
        select(ProviderHealth).where(ProviderHealth.provider == provider_name)
    )
    sports = session.execute(
        select(Sport)
        .join(Event, Event.sport_id == Sport.id)
        .join(Market, Market.event_id == Event.id)
        .where(Market.provider == provider_name)
        .distinct()
        .order_by(Sport.key)
    ).scalars().all()
    bookmaker_names = list(
        session.execute(
            select(distinct(Bookmaker.name))
            .join(Market, Market.bookmaker_id == Bookmaker.id)
            .where(Market.provider == provider_name)
            .order_by(Bookmaker.name)
        ).scalars()
    )
    competition_names = list(
        session.execute(
            select(distinct(Competition.name))
            .join(Event, Event.competition_id == Competition.id)
            .join(Market, Market.event_id == Event.id)
            .where(Market.provider == provider_name)
            .order_by(Competition.name)
        ).scalars()
    )
    market_types = list(
        session.execute(
            select(distinct(Market.market_type))
            .where(Market.provider == provider_name)
            .order_by(Market.market_type)
        ).scalars()
    )
    sport_coverage = []
    covered_pairs = expected_pairs = 0
    for sport in sports:
        expected = {item.value for item in provider.capabilities.sports.get(sport.key, [])}
        persisted = set(
            session.execute(
                select(distinct(Market.market_type))
                .join(Event, Event.id == Market.event_id)
                .where(
                    Event.sport_id == sport.id,
                    Market.provider == provider_name,
                )
            ).scalars()
        )
        covered = len(expected & persisted)
        covered_pairs += covered
        expected_pairs += len(expected)
        sport_coverage.append(
            {
                "sport": sport.key,
                "events": session.scalar(
                    select(func.count(distinct(Event.id)))
                    .join(Market, Market.event_id == Event.id)
                    .where(
                        Event.sport_id == sport.id,
                        Market.provider == provider_name,
                    )
                )
                or 0,
                "competitions": session.scalar(
                    select(func.count(distinct(Event.competition_id)))
                    .join(Market, Market.event_id == Event.id)
                    .where(
                        Event.sport_id == sport.id,
                        Market.provider == provider_name,
                    )
                )
                or 0,
                "supported_markets": sorted(expected),
                "persisted_markets": sorted(persisted),
                "coverage_percentage": round(covered / len(expected) * 100, 2) if expected else 0,
            }
        )
    event_count = session.scalar(
        select(func.count(distinct(Event.id)))
        .join(Market, Market.event_id == Event.id)
        .where(Market.provider == provider_name)
    ) or 0
    market_count = session.scalar(
        select(func.count()).select_from(Market).where(Market.provider == provider_name)
    ) or 0
    return {
        "provider": provider_name,
        "synthetic_data": provider_name == "mock",
        "bookmaker_availability_claimed": provider_name != "mock",
        "books": len(bookmaker_names),
        "bookmakers": bookmaker_names,
        "sports": len(sports),
        "competitions": len(competition_names),
        "competition_names": competition_names,
        "events": event_count,
        "markets": market_count,
        "market_types": market_types,
        "last_update": health.last_payload_at if health else None,
        "coverage_percentage": (
            round(covered_pairs / expected_pairs * 100, 2) if expected_pairs else 0
        ),
        "sport_coverage": sport_coverage,
        "capabilities": capabilities,
        "unsupported_features": provider.capabilities.unsupported_features,
    }


def provider_status(session: Session) -> list[dict]:
    rows = session.execute(select(ProviderHealth).order_by(ProviderHealth.provider)).scalars()
    return [
        {
            "provider": item.provider,
            "status": item.status,
            "last_attempt_at": item.last_attempt_at,
            "last_success_at": item.last_success_at,
            "last_payload_at": item.last_payload_at,
            "next_due_at": item.next_due_at,
            "consecutive_failures": item.consecutive_failures,
            "latency_ms": item.latency_ms,
            "quota_remaining": item.quota_remaining,
            "quota_reset_at": item.quota_reset_at,
        }
        for item in rows
    ]

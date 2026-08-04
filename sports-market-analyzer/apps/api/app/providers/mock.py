"""Deterministic, synthetic multi-sport odds provider."""
# ruff: noqa: E501

import hashlib
from datetime import UTC, datetime, time, timedelta
from decimal import Decimal

from app.core.config import get_settings
from app.providers.base import OddsProvider
from app.providers.dto import (
    BookmakerDTO,
    CompetitionDTO,
    EventDTO,
    EventStatus,
    MarketDTO,
    MarketType,
    ParticipantDTO,
    Period,
    ProviderCapabilities,
    ProviderPayload,
    SelectionDTO,
    SettlementScope,
)

_BUCKET_SECONDS = 300
_BOOKMAKERS = [
    ("mock-quasar-finch", "Mock Quasar Finch"),
    ("mock-velvet-comet", "Mock Velvet Comet"),
    ("mock-lantern-lab", "Mock Lantern Lab"),
    ("mock-copper-heron", "Mock Copper Heron"),
    ("mock-mosaic-wave", "Mock Mosaic Wave"),
]


def _bucket(now: datetime) -> datetime:
    now = now.astimezone(UTC).replace(microsecond=0)
    return datetime.fromtimestamp(int(now.timestamp()) // _BUCKET_SECONDS * _BUCKET_SECONDS, UTC)


def _decimal(value: float) -> Decimal:
    return Decimal(f"{value:.2f}")


def _jitter(seed: str, scale: float = 0.04) -> float:
    raw = int(hashlib.sha256(seed.encode()).hexdigest()[:8], 16)
    return ((raw % 2001) / 1000 - 1) * scale


def _priced(base: list[float], seed: str) -> list[Decimal]:
    shifted = [max(1.05, value * (1 + _jitter(f"{seed}:{idx}"))) for idx, value in enumerate(base)]
    return [_decimal(value) for value in shifted]


def _market(
    event_id: str,
    book_id: str,
    market_type: MarketType,
    names: list[tuple[str, str]],
    prices: list[float],
    *,
    period: Period,
    scope: SettlementScope,
    line: float | None = None,
    metadata: dict[str, object] | None = None,
) -> MarketDTO:
    line_key = "none" if line is None else str(line)
    market_id = f"{event_id}:{book_id}:{market_type.value}:{line_key}"
    decimal_prices = _priced(prices, market_id)
    return MarketDTO(
        provider_id=market_id,
        market_type=market_type,
        period=period,
        settlement_scope=scope,
        line=Decimal(str(line)) if line is not None else None,
        suspended=False,
        metadata=metadata or {"mutually_exclusive": True},
        selections=[
            SelectionDTO(
                provider_id=f"{market_id}:{key}",
                key=key,
                name=name,
                decimal_odds=decimal_prices[index],
                participant_provider_id=(
                    f"{event_id}:{key}" if key in {"home", "away"} else None
                ),
            )
            for index, (key, name) in enumerate(names)
        ],
    )


def _football_markets(event_id: str, book_id: str, home: str, away: str) -> list[MarketDTO]:
    period, scope = Period.FULL_MATCH, SettlementScope.REGULATION
    return [
        _market(event_id, book_id, MarketType.H2H, [("home", home), ("draw", "Draw"), ("away", away)], [2.25, 3.35, 3.10], period=period, scope=scope),
        _market(event_id, book_id, MarketType.ONE_X_TWO, [("home", home), ("draw", "Draw"), ("away", away)], [2.25, 3.35, 3.10], period=period, scope=scope),
        _market(event_id, book_id, MarketType.DRAW_NO_BET, [("home", home), ("away", away)], [1.72, 2.12], period=period, scope=scope),
        _market(event_id, book_id, MarketType.DOUBLE_CHANCE, [("home_draw", f"{home} or Draw"), ("away_draw", f"{away} or Draw"), ("home_away", "Either team")], [1.35, 1.54, 1.28], period=period, scope=scope, metadata={"mutually_exclusive": False}),
        _market(event_id, book_id, MarketType.TOTALS, [("over", "Over 2.5"), ("under", "Under 2.5")], [1.91, 1.95], period=period, scope=scope, line=2.5),
        _market(event_id, book_id, MarketType.BTTS, [("yes", "Yes"), ("no", "No")], [1.84, 2.02], period=period, scope=scope),
        _market(event_id, book_id, MarketType.ASIAN_HANDICAP, [("home", f"{home} -0.5"), ("away", f"{away} +0.5")], [1.98, 1.88], period=period, scope=scope, line=-0.5),
    ]


def _tennis_markets(event_id: str, book_id: str, home: str, away: str) -> list[MarketDTO]:
    period, scope = Period.FULL_MATCH, SettlementScope.REGULATION
    set_spread_rules = {
        "mutually_exclusive": True,
        "retirement_rule": "void",
        "walkover_void": True,
    }
    return [
        _market(event_id, book_id, MarketType.H2H, [("home", home), ("away", away)], [1.76, 2.16], period=period, scope=scope),
        _market(event_id, book_id, MarketType.GAME_SPREAD, [("home", f"{home} -2.5"), ("away", f"{away} +2.5")], [1.93, 1.93], period=period, scope=scope, line=-2.5),
        _market(event_id, book_id, MarketType.GAME_TOTAL, [("over", "Over 22.5 games"), ("under", "Under 22.5 games")], [1.90, 1.96], period=period, scope=scope, line=22.5),
        _market(event_id, book_id, MarketType.SET_SPREAD, [("home", f"{home} -1.5 sets"), ("away", f"{away} +1.5 sets")], [2.28, 1.68], period=period, scope=scope, line=-1.5, metadata=set_spread_rules),
    ]


def _basketball_markets(event_id: str, book_id: str, home: str, away: str) -> list[MarketDTO]:
    period, scope = Period.FULL_GAME, SettlementScope.OVERTIME_INCLUDED
    metadata = {"mutually_exclusive": True, "overtime_included": True}
    return [
        _market(event_id, book_id, MarketType.H2H, [("home", home), ("away", away)], [1.65, 2.32], period=period, scope=scope, metadata=metadata),
        _market(event_id, book_id, MarketType.SPREAD, [("home", f"{home} -4.5"), ("away", f"{away} +4.5")], [1.92, 1.94], period=period, scope=scope, line=-4.5, metadata=metadata),
        _market(event_id, book_id, MarketType.TOTAL, [("over", "Over 164.5"), ("under", "Under 164.5")], [1.91, 1.95], period=period, scope=scope, line=164.5, metadata=metadata),
    ]


def _baseball_markets(event_id: str, book_id: str, home: str, away: str) -> list[MarketDTO]:
    period, scope = Period.FULL_GAME, SettlementScope.EXTRA_INNINGS_INCLUDED
    metadata = {
        "mutually_exclusive": True,
        "action": True,
        "listed_pitcher": False,
        "extra_innings_included": True,
    }
    return [
        _market(event_id, book_id, MarketType.H2H, [("home", home), ("away", away)], [1.82, 2.08], period=period, scope=scope, metadata=metadata),
        _market(event_id, book_id, MarketType.RUN_LINE, [("home", f"{home} -1.5"), ("away", f"{away} +1.5")], [2.20, 1.72], period=period, scope=scope, line=-1.5, metadata=metadata),
        _market(event_id, book_id, MarketType.TOTAL, [("over", "Over 8.5"), ("under", "Under 8.5")], [1.94, 1.92], period=period, scope=scope, line=8.5, metadata=metadata),
    ]


class MockOddsProvider(OddsProvider):
    """Synthetic provider; names never represent available Romanian bookmakers."""

    name = "mock"

    @property
    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            provider=self.name,
            sports={
                "football": [MarketType.H2H, MarketType.ONE_X_TWO, MarketType.DRAW_NO_BET, MarketType.DOUBLE_CHANCE, MarketType.TOTALS, MarketType.BTTS, MarketType.ASIAN_HANDICAP],
                "tennis": [MarketType.H2H, MarketType.GAME_SPREAD, MarketType.GAME_TOTAL, MarketType.SET_SPREAD],
                "basketball": [MarketType.H2H, MarketType.SPREAD, MarketType.TOTAL],
                "baseball": [MarketType.H2H, MarketType.RUN_LINE, MarketType.TOTAL],
            },
            periods=[Period.FULL_MATCH, Period.FULL_GAME],
            settlement_scopes=[SettlementScope.REGULATION, SettlementScope.OVERTIME_INCLUDED, SettlementScope.EXTRA_INNINGS_INCLUDED],
            supports_live=False,
            supports_historical=False,
            supports_player_props=False,
            supports_multiple_regions=False,
            quota_requests=None,
            quota_window_seconds=None,
            unsupported_features=["live_odds", "historical_odds", "player_props", "multi_region", "real_bookmaker_availability"],
        )

    def collect(self, *, now: datetime | None = None) -> ProviderPayload:
        generated_at = _bucket(now or datetime.now(UTC))
        settings = get_settings()
        local_now = generated_at.astimezone(settings.timezone)
        day_end = datetime.combine(local_now.date(), time.max, settings.timezone)
        specs = [
            ("football", "Football", "Mock SuperLiga Romania", "RO", 10, "Bucharest Falcons", "Cluj Carpathians", _football_markets),
            ("tennis", "Tennis", "Mock ATP Masters 1000", None, 20, "Andrei Marin", "Luca Petrescu", _tennis_markets),
            ("basketball", "Basketball", "Mock NBA", "US", 30, "Danube Hoops", "Transylvania Bears", _basketball_markets),
            ("baseball", "Baseball", "Mock MLB", "US", 40, "Black Sea Waves", "Carpathian Bats", _baseball_markets),
        ]
        events: list[EventDTO] = []
        for index, (sport_key, sport_name, competition, country, priority, home, away, market_factory) in enumerate(specs):
            event_id = f"mock-{sport_key}-{local_now.date().isoformat()}"
            proposed = local_now + timedelta(minutes=35 + index * 15)
            starts_local = min(proposed, day_end)
            participants = [
                ParticipantDTO(provider_id=f"{event_id}:home", name=home, role="home", mapping_confidence=0.99),
                ParticipantDTO(provider_id=f"{event_id}:away", name=away, role="away", mapping_confidence=0.99),
            ]
            bookmakers = [
                BookmakerDTO(
                    provider_id=book_id,
                    name=book_name,
                    markets=market_factory(event_id, book_id, home, away),
                )
                for book_id, book_name in _BOOKMAKERS
            ]
            metadata: dict[str, object] = {"synthetic": True, "region_claimed": False}
            if sport_key == "baseball":
                metadata.update({"action": True, "listed_pitchers": [], "extra_innings_included": True})
            events.append(
                EventDTO(
                    provider_id=event_id,
                    sport_key=sport_key,
                    sport_name=sport_name,
                    competition=CompetitionDTO(
                        provider_id=f"mock-comp-{sport_key}",
                        name=competition,
                        country_code=country,
                        priority=priority,
                        mapping_confidence=0.99,
                    ),
                    participants=participants,
                    starts_at=starts_local.astimezone(UTC),
                    status=EventStatus.UPCOMING,
                    provider_timestamp=generated_at,
                    mapping_confidence=0.99,
                    bookmakers=bookmakers,
                    metadata=metadata,
                )
            )
        return ProviderPayload(
            provider=self.name,
            generated_at=generated_at,
            events=events,
            capabilities=self.capabilities,
        )

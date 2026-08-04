from datetime import UTC, datetime

from app.providers.dto import MarketType, SettlementScope
from app.providers.mock import MockOddsProvider

_REQUIRED_MARKETS = {
    "football": {
        MarketType.H2H,
        MarketType.ONE_X_TWO,
        MarketType.DRAW_NO_BET,
        MarketType.DOUBLE_CHANCE,
        MarketType.TOTALS,
        MarketType.BTTS,
        MarketType.ASIAN_HANDICAP,
    },
    "tennis": {
        MarketType.H2H,
        MarketType.GAME_SPREAD,
        MarketType.GAME_TOTAL,
        MarketType.SET_SPREAD,
    },
    "basketball": {MarketType.H2H, MarketType.SPREAD, MarketType.TOTAL},
    "baseball": {MarketType.H2H, MarketType.RUN_LINE, MarketType.TOTAL},
}


def test_mock_payload_has_four_sports_required_markets_and_five_synthetic_books() -> None:
    payload = MockOddsProvider().collect(now=datetime(2025, 1, 15, 10, 2, tzinfo=UTC))

    assert payload.provider == "mock"
    assert payload.generated_at == datetime(2025, 1, 15, 10, 0, tzinfo=UTC)
    assert {event.sport_key for event in payload.events} == set(_REQUIRED_MARKETS)
    assert "real_bookmaker_availability" in payload.capabilities.unsupported_features

    for event in payload.events:
        assert event.metadata["synthetic"] is True
        assert event.metadata["region_claimed"] is False
        assert event.starts_at.tzinfo is not None
        assert event.provider_timestamp.tzinfo is not None
        assert event.provider_timestamp == payload.generated_at
        assert len(event.bookmakers) == 5
        assert len({book.provider_id for book in event.bookmakers}) == 5
        assert all(book.name.startswith("Mock ") for book in event.bookmakers)
        for book in event.bookmakers:
            assert {market.market_type for market in book.markets} == _REQUIRED_MARKETS[
                event.sport_key
            ]


def test_mock_sport_specific_settlement_declarations_are_explicit() -> None:
    payload = MockOddsProvider().collect(now=datetime(2025, 1, 15, 10, tzinfo=UTC))
    by_sport = {event.sport_key: event for event in payload.events}

    for book in by_sport["tennis"].bookmakers:
        set_spread = next(
            market for market in book.markets if market.market_type == MarketType.SET_SPREAD
        )
        assert set_spread.metadata["retirement_rule"] == "void"
        assert set_spread.metadata["walkover_void"] is True

    for book in by_sport["basketball"].bookmakers:
        assert all(
            market.settlement_scope == SettlementScope.OVERTIME_INCLUDED
            and market.metadata["overtime_included"] is True
            for market in book.markets
        )

    for book in by_sport["baseball"].bookmakers:
        assert all(
            market.settlement_scope == SettlementScope.EXTRA_INNINGS_INCLUDED
            and market.metadata["action"] is True
            and market.metadata["listed_pitcher"] is False
            and market.metadata["extra_innings_included"] is True
            for market in book.markets
        )

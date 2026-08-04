"""Provider-independent canonical transport objects."""

from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class EventStatus(StrEnum):
    UPCOMING = "upcoming"
    LIVE = "live"
    FINISHED = "finished"
    CANCELLED = "cancelled"
    POSTPONED = "postponed"
    SUSPENDED = "suspended"


class MarketType(StrEnum):
    H2H = "h2h"
    ONE_X_TWO = "1x2"
    DRAW_NO_BET = "draw_no_bet"
    DOUBLE_CHANCE = "double_chance"
    TOTALS = "totals"
    BTTS = "btts"
    ASIAN_HANDICAP = "asian_handicap"
    GAME_SPREAD = "game_spread"
    GAME_TOTAL = "game_total"
    SET_SPREAD = "set_spread"
    SPREAD = "spread"
    TOTAL = "total"
    RUN_LINE = "run_line"


class Period(StrEnum):
    FULL_GAME = "full_game"
    FULL_MATCH = "full_match"


class SettlementScope(StrEnum):
    REGULATION = "regulation"
    OVERTIME_INCLUDED = "overtime_included"
    EXTRA_INNINGS_INCLUDED = "extra_innings_included"


class ParticipantDTO(BaseModel):
    provider_id: str
    name: str
    role: str | None = None
    mapping_confidence: float = Field(ge=0, le=1)


class SelectionDTO(BaseModel):
    provider_id: str
    key: str
    name: str
    decimal_odds: Decimal = Field(gt=1)
    participant_provider_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class MarketDTO(BaseModel):
    provider_id: str
    market_type: MarketType
    period: Period
    settlement_scope: SettlementScope
    line: Decimal | None = None
    suspended: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)
    selections: list[SelectionDTO] = Field(min_length=2)


class BookmakerDTO(BaseModel):
    provider_id: str
    name: str
    markets: list[MarketDTO]


class CompetitionDTO(BaseModel):
    provider_id: str
    name: str
    country_code: str | None = None
    priority: int = 100
    mapping_confidence: float = Field(ge=0, le=1)


class EventDTO(BaseModel):
    model_config = ConfigDict(use_enum_values=False)

    provider_id: str
    sport_key: str
    sport_name: str
    competition: CompetitionDTO
    participants: list[ParticipantDTO] = Field(min_length=2)
    starts_at: datetime
    status: EventStatus
    provider_timestamp: datetime
    mapping_confidence: float = Field(ge=0, le=1)
    bookmakers: list[BookmakerDTO]
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def timestamps_must_be_aware(self) -> "EventDTO":
        if self.starts_at.tzinfo is None or self.provider_timestamp.tzinfo is None:
            raise ValueError("event timestamps must include timezone information")
        return self


class ProviderCapabilities(BaseModel):
    provider: str
    sports: dict[str, list[MarketType]]
    periods: list[Period]
    settlement_scopes: list[SettlementScope]
    supports_live: bool
    supports_historical: bool
    supports_player_props: bool
    supports_multiple_regions: bool
    quota_requests: int | None = None
    quota_window_seconds: int | None = None
    unsupported_features: list[str]


class ProviderPayload(BaseModel):
    provider: str
    generated_at: datetime
    events: list[EventDTO]
    capabilities: ProviderCapabilities

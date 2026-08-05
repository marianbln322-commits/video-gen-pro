"""Public API response contracts."""

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    checks: dict[str, str] | None = None


class DashboardResponse(BaseModel):
    upcoming_events: int
    active_opportunities: int
    sports: int
    competitions: int
    bookmakers: int
    latest_provider_update: datetime | None
    provider_status: str


class LatestOddsResponse(BaseModel):
    bookmaker: str
    selection_id: UUID
    selection: str
    selection_key: str
    decimal_odds: Decimal
    suspended: bool
    provider_timestamp: datetime
    last_seen_at: datetime


class MarketResponse(BaseModel):
    id: UUID
    bookmaker: str
    market_type: str
    period: str
    settlement_scope: str
    line: Decimal | None
    metadata: dict[str, Any]
    selections: list[LatestOddsResponse]


class EventSummaryResponse(BaseModel):
    id: UUID
    sport: str
    competition: str
    name: str
    starts_at: datetime
    status: str
    mapping_confidence: Decimal
    bookmaker_count: int
    market_types: list[str]
    last_update: datetime | None


class EventDetailResponse(EventSummaryResponse):
    providers: list[str]
    metadata: dict[str, Any]
    markets: list[MarketResponse]


class OpportunityResponse(BaseModel):
    id: UUID
    event_id: UUID
    event: str
    sport: str
    competition: str
    starts_at: datetime
    bookmaker: str
    market_type: str
    selection: str
    decimal_odds: Decimal
    consensus_probability: Decimal
    expected_value: Decimal
    edge: Decimal
    score: Decimal
    score_components: dict[str, Any]
    review_required: bool
    last_seen_at: datetime


class CoverageSportResponse(BaseModel):
    sport: str
    events: int
    competitions: int
    supported_markets: list[str]
    persisted_markets: list[str]
    coverage_percentage: float = Field(ge=0, le=100)


class ProviderCoverageResponse(BaseModel):
    provider: str
    synthetic_data: bool
    bookmaker_availability_claimed: bool
    books: int
    bookmakers: list[str]
    sports: int
    competitions: int
    competition_names: list[str]
    events: int
    markets: int
    market_types: list[str]
    last_update: datetime | None
    coverage_percentage: float = Field(ge=0, le=100)
    sport_coverage: list[CoverageSportResponse]
    capabilities: dict[str, Any]
    unsupported_features: list[str]


class ProviderStatusResponse(BaseModel):
    provider: str
    status: str
    last_attempt_at: datetime | None
    last_success_at: datetime | None
    last_payload_at: datetime | None
    next_due_at: datetime | None
    consecutive_failures: int
    latency_ms: int | None
    quota_remaining: int | None
    quota_reset_at: datetime | None


class CollectionRunResponse(BaseModel):
    run_id: UUID
    provider: str
    bucket_at: datetime
    status: str
    events: int
    snapshots_inserted: int
    snapshots_refreshed: int
    idempotent_replay: bool
    analysis: dict[str, int]

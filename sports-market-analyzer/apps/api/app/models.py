"""Canonical SQLAlchemy 2 persistence model."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, TimestampMixin

UUID = uuid.UUID


class UUIDMixin:
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid.uuid4)


class User(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "users"
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    display_name: Mapped[str | None] = mapped_column(String(120))
    timezone: Mapped[str] = mapped_column(String(64), default="Europe/Bucharest")
    currency: Mapped[str] = mapped_column(String(3), default="RON")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Sport(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "sports"
    key: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Competition(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "competitions"
    __table_args__ = (UniqueConstraint("sport_id", "canonical_key"),)
    sport_id: Mapped[UUID] = mapped_column(ForeignKey("sports.id"), index=True)
    canonical_key: Mapped[str] = mapped_column(String(160))
    name: Mapped[str] = mapped_column(String(160), index=True)
    country_code: Mapped[str | None] = mapped_column(String(2))
    priority: Mapped[int] = mapped_column(Integer, default=100)


class Participant(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "participants"
    __table_args__ = (UniqueConstraint("sport_id", "canonical_key"),)
    sport_id: Mapped[UUID] = mapped_column(ForeignKey("sports.id"), index=True)
    canonical_key: Mapped[str] = mapped_column(String(180))
    name: Mapped[str] = mapped_column(String(180), index=True)


class Event(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "events"
    __table_args__ = (Index("ix_events_status_starts_at", "status", "starts_at"),)
    canonical_key: Mapped[str] = mapped_column(String(300), unique=True, index=True)
    sport_id: Mapped[UUID] = mapped_column(ForeignKey("sports.id"), index=True)
    competition_id: Mapped[UUID] = mapped_column(ForeignKey("competitions.id"), index=True)
    home_participant_id: Mapped[UUID | None] = mapped_column(ForeignKey("participants.id"))
    away_participant_id: Mapped[UUID | None] = mapped_column(ForeignKey("participants.id"))
    name: Mapped[str] = mapped_column(String(360))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    status: Mapped[str] = mapped_column(String(30), index=True)
    mapping_confidence: Mapped[Decimal] = mapped_column(Numeric(5, 4))
    provider_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class Bookmaker(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "bookmakers"
    canonical_key: Mapped[str] = mapped_column(String(180), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160), unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Market(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "markets"
    __table_args__ = (
        UniqueConstraint("provider", "provider_market_id"),
        Index(
            "ix_markets_consensus_group",
            "event_id",
            "market_type",
            "period",
            "settlement_scope",
            "line",
        ),
    )
    event_id: Mapped[UUID] = mapped_column(ForeignKey("events.id"), index=True)
    bookmaker_id: Mapped[UUID] = mapped_column(ForeignKey("bookmakers.id"), index=True)
    provider: Mapped[str] = mapped_column(String(50))
    provider_market_id: Mapped[str] = mapped_column(String(240))
    market_type: Mapped[str] = mapped_column(String(50), index=True)
    period: Mapped[str] = mapped_column(String(50))
    settlement_scope: Mapped[str] = mapped_column(String(50))
    line: Mapped[Decimal | None] = mapped_column(Numeric(9, 3))
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class Selection(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "selections"
    __table_args__ = (UniqueConstraint("provider", "provider_selection_id"),)
    market_id: Mapped[UUID] = mapped_column(ForeignKey("markets.id"), index=True)
    participant_id: Mapped[UUID | None] = mapped_column(ForeignKey("participants.id"))
    provider: Mapped[str] = mapped_column(String(50))
    provider_selection_id: Mapped[str] = mapped_column(String(280))
    key: Mapped[str] = mapped_column(String(100), index=True)
    name: Mapped[str] = mapped_column(String(180))
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class CollectionRun(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "collection_runs"
    __table_args__ = (UniqueConstraint("provider", "bucket_at"),)
    provider: Mapped[str] = mapped_column(String(50), index=True)
    bucket_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(30), index=True)
    event_count: Mapped[int] = mapped_column(Integer, default=0)
    snapshot_insert_count: Mapped[int] = mapped_column(Integer, default=0)
    snapshot_refresh_count: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str | None] = mapped_column(Text)


class OddsSnapshot(UUIDMixin, Base):
    __tablename__ = "odds_snapshots"
    __table_args__ = (
        UniqueConstraint("selection_id", "provider_timestamp", "fingerprint"),
        Index("ix_snapshots_selection_latest", "selection_id", "last_seen_at"),
        Index("ix_snapshots_provider_timestamp", "provider_timestamp"),
    )
    selection_id: Mapped[UUID] = mapped_column(ForeignKey("selections.id"), index=True)
    collection_run_id: Mapped[UUID] = mapped_column(ForeignKey("collection_runs.id"), index=True)
    decimal_odds: Mapped[Decimal] = mapped_column(Numeric(10, 4))
    suspended: Mapped[bool] = mapped_column(Boolean, default=False)
    fingerprint: Mapped[str] = mapped_column(String(64))
    provider_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class ProviderMapping(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "provider_mappings"
    __table_args__ = (UniqueConstraint("provider", "entity_type", "provider_entity_id"),)
    provider: Mapped[str] = mapped_column(String(50), index=True)
    entity_type: Mapped[str] = mapped_column(String(40))
    provider_entity_id: Mapped[str] = mapped_column(String(240))
    canonical_entity_id: Mapped[UUID] = mapped_column(index=True)
    confidence: Mapped[Decimal] = mapped_column(Numeric(5, 4))
    mapping_method: Mapped[str] = mapped_column(String(40), default="provider_exact")


class AnalysisResult(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "analysis_results"
    __table_args__ = (UniqueConstraint("odds_snapshot_id"),)
    odds_snapshot_id: Mapped[UUID] = mapped_column(ForeignKey("odds_snapshots.id"), index=True)
    consensus_probability: Mapped[Decimal] = mapped_column(Numeric(10, 8))
    implied_probability: Mapped[Decimal] = mapped_column(Numeric(10, 8))
    no_vig_probability: Mapped[Decimal] = mapped_column(Numeric(10, 8))
    expected_value: Mapped[Decimal] = mapped_column(Numeric(10, 8), index=True)
    edge: Mapped[Decimal] = mapped_column(Numeric(10, 8))
    score: Mapped[Decimal] = mapped_column(Numeric(6, 2), index=True)
    eligible: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    review_required: Mapped[bool] = mapped_column(Boolean, default=False)
    quarantined: Mapped[bool] = mapped_column(Boolean, default=False)
    reasons: Mapped[list[str]] = mapped_column(JSON, default=list)
    score_components: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    analyzed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Opportunity(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "opportunities"
    __table_args__ = (
        UniqueConstraint("analysis_result_id"),
        Index("ix_opportunities_active", "status", "expires_at"),
    )
    analysis_result_id: Mapped[UUID] = mapped_column(ForeignKey("analysis_results.id"))
    event_id: Mapped[UUID] = mapped_column(ForeignKey("events.id"), index=True)
    selection_id: Mapped[UUID] = mapped_column(ForeignKey("selections.id"), index=True)
    odds_snapshot_id: Mapped[UUID] = mapped_column(ForeignKey("odds_snapshots.id"))
    status: Mapped[str] = mapped_column(String(30), default="active")
    review_required: Mapped[bool] = mapped_column(Boolean, default=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class SavedOpportunity(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "saved_opportunities"
    __table_args__ = (UniqueConstraint("user_id", "opportunity_id"),)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    opportunity_id: Mapped[UUID] = mapped_column(ForeignKey("opportunities.id"), index=True)
    notes: Mapped[str | None] = mapped_column(Text)


class Settlement(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "settlements"
    opportunity_id: Mapped[UUID | None] = mapped_column(ForeignKey("opportunities.id"), index=True)
    event_id: Mapped[UUID] = mapped_column(ForeignKey("events.id"), index=True)
    result: Mapped[str] = mapped_column(String(30))
    settled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class ApplicationSetting(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "application_settings"
    key: Mapped[str] = mapped_column(String(120), unique=True)
    value_json: Mapped[Any] = mapped_column(JSON)
    description: Mapped[str | None] = mapped_column(Text)


class ProviderHealth(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "provider_health"
    provider: Mapped[str] = mapped_column(String(50), unique=True)
    status: Mapped[str] = mapped_column(String(30), index=True)
    last_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_success_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_payload_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    next_due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    consecutive_failures: Mapped[int] = mapped_column(Integer, default=0)
    latency_ms: Mapped[int | None] = mapped_column(Integer)
    quota_remaining: Mapped[int | None] = mapped_column(Integer)
    quota_reset_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    capability_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    last_error: Mapped[str | None] = mapped_column(Text)


class AuditLog(UUIDMixin, Base):
    __tablename__ = "audit_logs"
    actor_user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), index=True)
    action: Mapped[str] = mapped_column(String(100), index=True)
    entity_type: Mapped[str] = mapped_column(String(60))
    entity_id: Mapped[UUID | None] = mapped_column(index=True)
    details_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class FilterProfile(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "filter_profiles"
    __table_args__ = (UniqueConstraint("user_id", "name"),)
    user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    filters_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class PaperBet(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "paper_bets"
    user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), index=True)
    opportunity_id: Mapped[UUID] = mapped_column(ForeignKey("opportunities.id"), index=True)
    stake_ron: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    odds: Mapped[Decimal] = mapped_column(Numeric(10, 4))
    status: Mapped[str] = mapped_column(String(30), default="open", index=True)
    placed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    settled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    profit_loss_ron: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))

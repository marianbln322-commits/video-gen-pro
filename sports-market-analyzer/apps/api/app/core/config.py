"""Environment-backed application settings."""

from functools import lru_cache
from zoneinfo import ZoneInfo

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_env: str = "development"
    app_timezone: str = "Europe/Bucharest"
    app_currency: str = "RON"
    odds_format: str = "decimal"
    active_provider: str = "mock"

    database_url: str = "postgresql+psycopg://odds_app:change-me-local-only@db:5432/odds_analyzer"
    redis_url: str = "redis://redis:6379/0"
    celery_broker_url: str = "redis://redis:6379/1"
    celery_result_backend: str = "redis://redis:6379/2"
    cors_origins: str = "http://localhost:3022"

    the_odds_api_key: SecretStr | None = None
    the_odds_api_base_url: str = "https://api.the-odds-api.com/v4"

    default_poll_seconds: int = 300
    near_event_poll_seconds: int = 120
    imminent_event_poll_seconds: int = 60
    fast_feed_max_age_seconds: int = 300
    standard_feed_max_age_seconds: int = 600
    stop_recommendations_before_seconds: int = 120

    min_bookmakers: int = 4
    high_confidence_bookmakers: int = 5
    min_ev: float = 0.03
    min_edge: float = 0.02
    min_mapping_confidence: float = 0.95
    min_opportunity_score: float = 70.0
    min_odds: float = 1.40
    max_odds: float = 4.00

    raw_snapshot_retention_days: int = 90
    hourly_aggregate_retention_days: int = 365

    paper_bankroll_ron: float = 10_000
    paper_default_stake_fraction: float = 0.005
    paper_max_stake_fraction: float = 0.01
    paper_daily_loss_limit: float = 0.03
    paper_max_daily_recommendations: int = 10

    score_value_weight: float = 0.35
    score_freshness_weight: float = 0.25
    score_agreement_weight: float = 0.20
    score_coverage_weight: float = 0.20

    @property
    def cors_origin_list(self) -> list[str]:
        return [part.strip() for part in self.cors_origins.split(",") if part.strip()]

    @field_validator("app_timezone")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        ZoneInfo(value)
        return value

    @field_validator("active_provider")
    @classmethod
    def validate_provider(cls, value: str) -> str:
        if value != "mock":
            raise ValueError("Phase 1 supports ACTIVE_PROVIDER=mock only")
        return value

    @property
    def timezone(self) -> ZoneInfo:
        return ZoneInfo(self.app_timezone)


@lru_cache
def get_settings() -> Settings:
    return Settings()

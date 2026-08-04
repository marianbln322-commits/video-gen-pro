"""FastAPI application and Phase 1 HTTP endpoints."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from fastapi.middleware.cors import CORSMiddleware
from redis import Redis
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.database import get_db
from app.providers.registry import get_active_provider
from app.schemas import (
    CollectionRunResponse,
    DashboardResponse,
    EventDetailResponse,
    EventSummaryResponse,
    HealthResponse,
    OpportunityResponse,
    ProviderCoverageResponse,
    ProviderStatusResponse,
)
from app.services import queries
from app.services.analysis import analyze_latest
from app.services.collection import collect_provider

configure_logging()
settings = get_settings()
app = FastAPI(
    title="Sports Market Analyzer API",
    version="1.0.0",
    description="Provider-neutral, synthetic-first multi-sport odds analysis backend.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)
DbSession = Annotated[Session, Depends(get_db)]


@app.get("/health/live", response_model=HealthResponse, tags=["health"])
def live() -> HealthResponse:
    return HealthResponse(status="ok")


@app.get("/health/ready", response_model=HealthResponse, tags=["health"])
def ready(response: Response, db: DbSession) -> HealthResponse:
    checks: dict[str, str] = {}
    try:
        db.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception:
        checks["database"] = "unavailable"
        db.rollback()
    redis_client = Redis.from_url(settings.redis_url, socket_connect_timeout=2, socket_timeout=2)
    try:
        checks["redis"] = "ok" if redis_client.ping() else "unavailable"
    except Exception:
        checks["redis"] = "unavailable"
    finally:
        redis_client.close()
    ready_status = all(value == "ok" for value in checks.values())
    if not ready_status:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return HealthResponse(status="ready" if ready_status else "not_ready", checks=checks)


@app.get("/api/v1/dashboard", response_model=DashboardResponse, tags=["dashboard"])
def get_dashboard(db: DbSession) -> dict:
    return queries.dashboard(db)


@app.get("/api/v1/events", response_model=list[EventSummaryResponse], tags=["events"])
def get_events(
    db: DbSession,
    window: Literal["today", "next_24h"] = Query(default="today"),
    sport: str | None = Query(default=None),
) -> list[dict]:
    return queries.list_events(db, window=window, sport=sport)


@app.get("/api/v1/events/{event_id}", response_model=EventDetailResponse, tags=["events"])
def get_event(event_id: UUID, db: DbSession) -> dict:
    return queries.event_detail(db, event_id)


@app.get(
    "/api/v1/opportunities",
    response_model=list[OpportunityResponse],
    tags=["analysis"],
)
def get_opportunities(db: DbSession) -> list[dict]:
    return queries.opportunities(db)


@app.get(
    "/api/v1/provider-coverage",
    response_model=ProviderCoverageResponse,
    tags=["providers"],
)
def get_provider_coverage(db: DbSession) -> dict:
    return queries.provider_coverage(db)


@app.get(
    "/api/v1/providers/status",
    response_model=list[ProviderStatusResponse],
    tags=["providers"],
)
def get_provider_status(db: DbSession) -> list[dict]:
    return queries.provider_status(db)


@app.post(
    "/api/v1/collection/run",
    response_model=CollectionRunResponse,
    tags=["collection"],
)
def run_collection(db: DbSession) -> dict:
    if settings.app_env.casefold() not in {"development", "local", "test"}:
        raise HTTPException(status_code=403, detail="Local collection trigger is disabled")
    summary = collect_provider(db, get_active_provider())
    analysis = analyze_latest(db)
    return {
        "run_id": summary.run_id,
        "provider": summary.provider,
        "bucket_at": summary.bucket_at,
        "status": summary.status,
        "events": summary.events,
        "snapshots_inserted": summary.snapshots_inserted,
        "snapshots_refreshed": summary.snapshots_refreshed,
        "idempotent_replay": summary.idempotent_replay,
        "analysis": analysis,
    }

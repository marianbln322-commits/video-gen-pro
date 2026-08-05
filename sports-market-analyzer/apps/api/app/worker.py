"""Celery worker and once-per-minute adaptive scheduler."""

import logging

from celery import Celery

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.database import SessionLocal
from app.providers.registry import get_active_provider
from app.services.analysis import analyze_latest
from app.services.scheduler import collect_if_due

configure_logging()
logger = logging.getLogger(__name__)
settings = get_settings()
celery_app = Celery(
    "sports_market_analyzer",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)
celery_app.conf.update(
    timezone=settings.app_timezone,
    enable_utc=True,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    beat_schedule={
        "adaptive-provider-collection": {
            "task": "app.worker.adaptive_collection",
            "schedule": 60.0,
        }
    },
)


@celery_app.task(name="app.worker.adaptive_collection")
def adaptive_collection() -> dict[str, object]:
    with SessionLocal() as session:
        summary = collect_if_due(session, get_active_provider())
        if summary is None:
            return {"status": "not_due"}
        analysis = analyze_latest(session)
        logger.info(
            "adaptive collection analyzed",
            extra={"context": {"run_id": summary.run_id, **analysis}},
        )
        return {"status": summary.status, "run_id": summary.run_id, "analysis": analysis}

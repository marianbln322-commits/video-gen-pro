"""Idempotently collect and analyze the current mock-provider bucket."""

import logging

from app.core.logging import configure_logging
from app.database import SessionLocal
from app.providers.registry import get_active_provider
from app.services.analysis import analyze_latest
from app.services.collection import collect_provider


def main() -> None:
    configure_logging()
    logger = logging.getLogger(__name__)
    with SessionLocal() as session:
        summary = collect_provider(session, get_active_provider())
        analysis = analyze_latest(session)
        logger.info(
            "mock seed completed",
            extra={
                "context": {
                    "run_id": summary.run_id,
                    "idempotent_replay": summary.idempotent_replay,
                    **analysis,
                }
            },
        )


if __name__ == "__main__":
    main()

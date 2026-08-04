"""PostgreSQL-only replay integration coverage.

The test uses only TEST_DATABASE_URL and an isolated temporary schema. It refuses database
names that do not visibly identify themselves as test databases.
"""

import os
import uuid
from datetime import UTC, datetime

import pytest

_CONFIGURED_TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
if not _CONFIGURED_TEST_DATABASE_URL:
    pytest.skip("TEST_DATABASE_URL is not set", allow_module_level=True)

from sqlalchemy import create_engine, func, select, text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.database import Base  # noqa: E402
from app.models import CollectionRun, OddsSnapshot  # noqa: E402
from app.providers.mock import MockOddsProvider  # noqa: E402
from app.services.collection import collect_provider  # noqa: E402

pytestmark = pytest.mark.integration


def _test_database_url() -> str:
    url = _CONFIGURED_TEST_DATABASE_URL
    parsed = make_url(url)
    if parsed.get_backend_name() != "postgresql":
        pytest.fail("TEST_DATABASE_URL must use PostgreSQL")
    if not parsed.database or "test" not in parsed.database.casefold():
        pytest.fail("TEST_DATABASE_URL database name must contain 'test'; refusing unsafe target")
    return url


def test_same_mock_collection_bucket_replays_without_extra_snapshots() -> None:
    database_url = _test_database_url()
    schema = f"phase1_{uuid.uuid4().hex}"
    admin_engine = create_engine(database_url, pool_pre_ping=True)
    with admin_engine.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))

    test_engine = create_engine(
        database_url,
        pool_pre_ping=True,
        connect_args={"options": f"-csearch_path={schema}"},
    )
    try:
        Base.metadata.create_all(test_engine)
        with Session(test_engine, expire_on_commit=False) as session:
            now = datetime(2025, 1, 15, 10, 2, tzinfo=UTC)
            first = collect_provider(session, MockOddsProvider(), now=now)
            first_snapshot_count = session.scalar(
                select(func.count()).select_from(OddsSnapshot)
            )

            second = collect_provider(session, MockOddsProvider(), now=now)
            second_snapshot_count = session.scalar(
                select(func.count()).select_from(OddsSnapshot)
            )
            run_count = session.scalar(select(func.count()).select_from(CollectionRun))

        assert first.idempotent_replay is False
        assert first_snapshot_count == first.snapshots_inserted
        assert first_snapshot_count and first_snapshot_count > 0
        assert second.idempotent_replay is True
        assert second.run_id == first.run_id
        assert second_snapshot_count == first_snapshot_count
        assert run_count == 1
    finally:
        test_engine.dispose()
        with admin_engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        admin_engine.dispose()

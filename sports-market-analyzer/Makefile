.PHONY: init up down logs ps migrate seed test test-integration lint typecheck verify

init:
	@test -f .env || cp .env.example .env

down:
	docker compose down

up: init
	docker compose up -d --build

logs:
	docker compose logs --tail=200

ps:
	docker compose ps

migrate:
	docker compose run --rm api alembic upgrade head

seed:
	docker compose run --rm api python -m app.scripts.seed_mock

test:
	docker compose run --rm api pytest -q -m "not integration"

test-integration:
	docker compose --profile test up -d --wait db_test
	docker compose --profile test run --rm -e TEST_DATABASE_URL=postgresql+psycopg://odds_app:change-me-local-only@db_test:5432/odds_analyzer_test api pytest -q -m integration

lint:
	docker compose run --rm api ruff check app tests

typecheck:
	docker compose run --rm web npm run typecheck

verify: test lint
	docker compose run --rm web npm run lint
	docker compose run --rm web npm run typecheck
	docker compose run --rm web npm run build

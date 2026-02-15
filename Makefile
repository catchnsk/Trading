.PHONY: up down build logs test lint format seed migrate shell-backend shell-frontend

up:
	cp -n .env.example .env 2>/dev/null || true
	docker-compose up --build -d

down:
	docker-compose down

build:
	docker-compose build

logs:
	docker-compose logs -f

logs-backend:
	docker-compose logs -f backend

logs-frontend:
	docker-compose logs -f frontend

test-backend:
	docker-compose exec backend pytest tests/ -v

test-frontend:
	docker-compose exec frontend npm test

lint-backend:
	docker-compose exec backend ruff check app/ tests/

lint-frontend:
	docker-compose exec frontend npm run lint

format-backend:
	docker-compose exec backend black app/ tests/

seed:
	docker-compose exec backend python -m app.seed

migrate:
	docker-compose exec backend alembic upgrade head

migrate-new:
	docker-compose exec backend alembic revision --autogenerate -m "$(msg)"

shell-backend:
	docker-compose exec backend bash

shell-frontend:
	docker-compose exec frontend sh

psql:
	docker-compose exec postgres psql -U trader -d trading

redis-cli:
	docker-compose exec redis redis-cli

kill-switch:
	curl -X POST http://localhost:8000/api/v1/strategies/kill-switch \
		-H "Authorization: Bearer $$(cat .token 2>/dev/null)"

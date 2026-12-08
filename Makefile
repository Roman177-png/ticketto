.PHONY: up down migrate test lint typecheck fmt shell

up:
	docker compose up -d --build

down:
	docker compose down

migrate:
	docker compose exec backend python manage.py migrate

test:
	docker compose exec -e DJANGO_SETTINGS_MODULE=config.settings.test backend pytest
	docker compose exec frontend npm run build

lint:
	docker compose exec backend ruff check .
	docker compose exec frontend npm run lint

typecheck:
	docker compose exec backend mypy .
	docker compose exec frontend npm run typecheck

fmt:
	docker compose exec backend ruff format .
	docker compose exec frontend npm run format

shell:
	docker compose exec backend python manage.py shell

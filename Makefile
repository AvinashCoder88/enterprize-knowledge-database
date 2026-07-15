.PHONY: install run test lint typecheck compose-up init-db seed

install:
	python -m pip install -e ".[dev]"

run:
	uvicorn app.main:app --reload --port 8000

test:
	pytest

lint:
	ruff check .

typecheck:
	mypy app

compose-up:
	docker compose up -d postgres

init-db:
	python scripts/init_db.py

seed:
	python scripts/seed_incidents.py

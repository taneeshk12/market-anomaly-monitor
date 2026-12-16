# Convenience commands. Run `make help` for an overview.

PYTHON ?= python3.11
PY     := .venv/bin/python
DBT    := cd dbt && ../.venv-dbt/bin/dbt

-include .env
export

.DEFAULT_GOAL := help
.PHONY: help install up down db-shell backfill ingest dbt-profile dbt-build dbt-freshness detect evaluate surprises hourly study dashboard daily image docker-daily airflow-up airflow-down practice-up practice-run practice-down test test-unit lint format

help:  ## Show available targets
	@grep -hE '^[a-zA-Z_-]+:.*?## ' $(firstword $(MAKEFILE_LIST)) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-14s %s\n", $$1, $$2}'

install:  ## Create both virtualenvs (pipeline + dbt)
	$(PYTHON) -m venv .venv && $(PY) -m pip install -r requirements-dev.txt
	$(PYTHON) -m venv .venv-dbt && .venv-dbt/bin/pip install -r requirements-dbt.txt

up:  ## Start PostgreSQL and wait until it is healthy
	docker compose up -d --wait

down:  ## Stop PostgreSQL (data is kept)
	docker compose down

db-shell:  ## Open psql inside the container
	docker compose exec db psql -U $(POSTGRES_USER) -d $(POSTGRES_DB)

backfill:  ## Load all history since START_DATE (about 3 minutes the first time)
	$(PY) -m ingestion --backfill

ingest:  ## Load the last 10 days (safe to repeat)
	$(PY) -m ingestion

dbt-profile:
	@test -f dbt/profiles.yml || cp dbt/profiles.example.yml dbt/profiles.yml

dbt-build: dbt-profile  ## Build all models and run all data tests
	$(DBT) build --profiles-dir . --project-dir .

dbt-freshness: dbt-profile  ## Check that the newest day in each source is recent
	$(DBT) source freshness --profiles-dir . --project-dir .

detect:  ## Score every day, save the alerts and print a summary
	$(PY) -m detection

evaluate:  ## Compare the detector with the labels -> docs/EVALUATION.md
	$(PY) -m detection.evaluate

surprises:  ## download the ECB's EA-MPD surprise data (checked by SHA-256) to data/external/
	$(PY) -m analysis.ea_mpd

hourly:  ## download Binance hourly klines (checksum-verified) for the ECB study to data/raw/binance_1h/
	$(PY) -m analysis.hourly

study:  ## ECB rate-decision study -> docs/ECB_STUDY.md and its charts
	$(PY) -m analysis.ecb_study
	$(PY) -m analysis.figures

dashboard:  ## Open the dashboard on http://localhost:8501
	$(PY) -m streamlit run app/dashboard.py --server.address 127.0.0.1  # this machine only

daily: ingest dbt-freshness dbt-build detect  ## Everything the daily run does

image:  ## Build the Docker image of the daily job
	docker compose build daily

docker-daily: image  ## Run the daily job in its container, like in the cloud
	docker compose run --rm daily

airflow-up:  ## Start local Airflow on http://localhost:8085 (the DAG starts paused)
	docker compose --profile airflow up -d --build --wait airflow

airflow-down:  ## Stop local Airflow (keeps its history)
	docker compose --profile airflow stop airflow

practice-up: image  ## Create the AWS setup in a local emulator (Floci) and push the image to it
	infra/floci/practice.sh up

practice-run:  ## Run the daily task in the emulator, with a short history
	infra/floci/practice.sh run --backfill

practice-down:  ## Remove everything from the emulator and stop it
	infra/floci/practice.sh down

test-unit:  ## Unit tests (no database, no network)
	$(PY) -m pytest tests/unit

# Integration tests use a throwaway mam_test_* database. `@` keeps the password out of the terminal.
test:  ## All tests with coverage (needs `make up`)
	@TEST_PG_ADMIN_URL="postgresql://$(POSTGRES_USER):$(POSTGRES_PASSWORD)@$(POSTGRES_HOST):$(POSTGRES_PORT)/postgres" \
		$(PY) -m pytest --cov=ingestion --cov=detection --cov-report=term-missing

lint:  ## Ruff lint + format check
	.venv/bin/ruff check . && .venv/bin/ruff format --check .

format:  ## Auto-fix lint issues and format code
	.venv/bin/ruff check --fix . && .venv/bin/ruff format .

SHELL := /bin/bash
COMPOSE := docker compose
PG_USER ?= yukai
PG_DB   ?= yukai

.PHONY: help up down build logs migrate revision seed psql test lint sh-api sh-web reset

help: ## Show available targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

up: ## Start all services in the background
	$(COMPOSE) up -d --build
	@echo "api  -> http://localhost:8000/health"
	@echo "docs -> http://localhost:8000/docs"
	@echo "web  -> http://localhost:3000"

down: ## Stop all services (keeps the database volume)
	$(COMPOSE) down

build: ## Rebuild images without starting
	$(COMPOSE) build

logs: ## Tail logs from all services
	$(COMPOSE) logs -f --tail=100

migrate: ## Apply all Alembic migrations
	$(COMPOSE) exec api alembic upgrade head

revision: ## Create a new migration: make revision m="add x"
	$(COMPOSE) exec api alembic revision --autogenerate -m "$(m)"

seed: ## Load the demo dataset
	$(COMPOSE) exec api python -m app.seed.seed

psql: ## Open a psql shell on the database
	$(COMPOSE) exec postgres psql -U $(PG_USER) -d $(PG_DB)

test: ## Run the matching-engine test suite
	$(COMPOSE) exec api pytest -q

lint: ## Type-check and lint the backend
	$(COMPOSE) exec api ruff check app
	$(COMPOSE) exec api mypy app

sh-api: ## Shell into the api container
	$(COMPOSE) exec api bash

sh-web: ## Shell into the web container
	$(COMPOSE) exec web sh

reset: ## Destroy the database volume and rebuild from scratch
	$(COMPOSE) down -v
	$(COMPOSE) up -d --build
	@echo "Waiting for api to become healthy..."
	@until [ "$$($(COMPOSE) ps -q api | xargs docker inspect -f '{{.State.Health.Status}}' 2>/dev/null)" = "healthy" ]; do sleep 2; done
	$(MAKE) migrate
	$(MAKE) seed

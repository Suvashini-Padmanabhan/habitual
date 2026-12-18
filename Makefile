.PHONY: help install db migrate api web test lint up down

help: ## Show targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*## "}{printf "  %-10s %s\n",$$1,$$2}'

install: ## Install backend and frontend dependencies
	cd backend && python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
	cd frontend && npm install

db: ## Start only PostgreSQL in Docker
	docker compose up -d db

migrate: ## Apply database migrations
	cd backend && .venv/bin/alembic upgrade head

api: ## Run the API with auto-reload on :8000 (docs at /api/docs)
	cd backend && .venv/bin/uvicorn app.main:app --reload

web: ## Run the web app on :5173 (proxies /api to :8000)
	cd frontend && npm run dev

test: ## Run all tests
	cd backend && .venv/bin/pytest
	cd frontend && npm test

lint: ## Lint everything
	cd backend && .venv/bin/ruff check . && .venv/bin/ruff format --check .
	cd frontend && npm run lint

up: ## Build and run the whole stack in Docker on :8080
	docker compose up --build

down: ## Stop the stack (add -v to also delete the database volume)
	docker compose down

# Habitual: full-stack habit tracker

[![CI](https://github.com/Suvashini-Padmanabhan/habitual/actions/workflows/ci.yml/badge.svg)](https://github.com/Suvashini-Padmanabhan/habitual/actions/workflows/ci.yml)

Track habits with typed goals (yes/no, quantity, time, and things you want to quit), keep forgiving streaks, run focus timers, and see where your week is strong or weak.

**React + FastAPI + PostgreSQL**, containerised with Docker and tested in CI against a real Postgres.

| Today | Calendar | Insights |
| --- | --- | --- |
| ![Today](docs/screenshots/today.png) | ![Calendar](docs/screenshots/calendar.png) | ![Insights](docs/screenshots/insights.png) |

> **Live demo:** _add your deployed URL here_ &nbsp;·&nbsp; **API docs:** `/api/docs` (Swagger UI, generated from the code)

## Architecture

```mermaid
flowchart LR
  subgraph Browser
    UI[React 19 + React Router<br/>TanStack Query cache]
  end
  subgraph Docker Compose
    N[nginx<br/>static files + /api proxy]
    API[FastAPI<br/>routes → services → domain]
    DB[(PostgreSQL 16)]
  end
  UI -- HTTPS --> N
  N -- /api/* --> API
  API -- SQLAlchemy 2.0 --> DB
  M[Alembic migrations] -. run at container start .-> DB
```

The backend is layered so each part has one job:

| Layer | Folder | Responsibility |
| --- | --- | --- |
| Routes | `backend/app/api` | HTTP only: parse, validate (Pydantic), call a service, shape the response |
| Services | `backend/app/services` | Use-cases and transactions (SQLAlchemy). Load data, call the domain, save |
| **Domain** | `backend/app/domain` | **Pure functions** with no DB or HTTP: streaks, completion, insights, motivation |
| Models / schemas | `app/models.py`, `app/schemas.py` | Database tables and API contracts |

The frontend is a thin client: the server computes streaks, calendar and insights; React renders them. Server state lives in TanStack Query (caching, optimistic updates, retries), not in hand-rolled `useState`.

## Features

- **Typed goals:** yes/no (gym, yoga), quantity (water), time (work, relax, sleep), avoid/limit (smoking, drinking) with per-habit schedules.
- **Forgiving streaks:** counted over *scheduled* days, so rest days never break them. One miss is forgiven; two in a row reset ("never miss twice"). Avoid-habits are strict: *days clean*.
- **Timer:** stopwatch or 25/50 min focus sessions. The **server owns the start time**, so a running timer survives reloads and shows on any device.
- **Reminders:** per-habit time, in-app banner plus optional browser notification.
- **Motivation:** a "why" note per habit, milestone badges, context-aware messages (streak at risk, comeback, all done).
- **Calendar analytics:** 20-week heatmap, month view, per-habit filter, weekly trend, best weekday, 30-day consistency, mood ↔ habit correlation.
- **Quitting tools:** slip logging with triggers, a 10-minute "ride out the urge" breathing timer, money saved.
- **Data:** JSON export/import (atomic), one-click demo data, dark mode.

## Run it

**Everything in Docker** (needs Docker only):

```bash
cp .env.example .env      # optional; sensible defaults exist
docker compose up --build
```

Open http://localhost:8080 and press **Load demo data**. Interactive API docs (Swagger UI) are at http://localhost:8080/api/docs.

**Local development** (hot reload):

```bash
make install     # backend venv + frontend deps
make db          # PostgreSQL in Docker (or point DATABASE_URL at any Postgres)
cp backend/.env.example backend/.env
make migrate     # apply Alembic migrations
make api         # http://localhost:8000  (Swagger UI at /api/docs)
make web         # http://localhost:5173  (proxies /api to :8000)
```

SQLite works with zero setup: `DATABASE_URL=sqlite:///./habitual.db` (the default).

## API at a glance

| Method & path | Purpose |
| --- | --- |
| `GET/POST /api/habits`, `GET/PUT/DELETE /api/habits/{id}` | Habit CRUD |
| `PUT /api/habits/{id}/logs/{date}` | Set a day's value |
| `POST /api/habits/{id}/logs/{date}/increment` | **Atomic** add/subtract (safe under rapid taps) |
| `POST /api/habits/{id}/slips` · `DELETE …/slips/latest` · `POST …/urges` | Quitting tools |
| `PUT /api/moods/{date}` | Daily mood (1–5) |
| `GET /api/timer` · `POST /api/timer/start` · `POST /api/timer/stop` · `DELETE /api/timer` | Server-owned timer |
| `GET /api/days/{date}?today=` | Everything the Today screen needs, in one call |
| `GET /api/calendar?start=&end=&habit_id=` | Per-day completion for heatmaps |
| `GET /api/insights?today=` | Trends, weekday stats, correlations, triggers |
| `GET /api/export` · `POST /api/import` · `DELETE /api/data` · `POST /api/demo` | Data management |
| `GET /api/health` | Liveness + database check |

Errors are consistent JSON: `{"detail": "Habit not found", "code": "not_found"}`; validation errors use FastAPI's 422 format.

## Testing and CI

```bash
make test        # pytest (backend) + vitest (frontend)
make lint        # ruff + eslint
```

- **Backend (pytest):** domain rules as pure unit tests, the API end to end with `TestClient`, a **migration drift test** (the Alembic migration must produce exactly the schema the models describe), and a **concurrency test** (40 parallel increments must all be counted). The same suite runs on SQLite and PostgreSQL (`TEST_DATABASE_URL`).
- **Frontend (vitest + Testing Library):** API client behaviour, formatting rules and component behaviour with mocked `fetch`.
- **GitHub Actions (`.github/workflows`)**
  - `ci.yml`: lint, tests on Python 3.12 and 3.13 (SQLite + a real Postgres service, 90% coverage gate), `alembic upgrade head && alembic check`, frontend lint/test/build, then builds both images, starts the whole Compose stack and smoke-tests it through nginx.
  - `publish.yml`: on a `v*.*.*` tag, builds and pushes `…-api` and `…-web` images to GitHub Container Registry.
  - Dependabot keeps pip, npm, Docker and Actions dependencies current.

## Design decisions

The reasoning behind the main choices is in [`docs/decisions.md`](docs/decisions.md). Highlights:

- **The client tells the server what "today" is.** Streaks and "today" never depend on the server's timezone.
- **Business rules are pure functions**, separate from SQL and HTTP, so they are fast to test and easy to change.
- **Atomic increments** (row lock + retry on the unique constraint) instead of read-modify-write from the client.
- **Optimistic UI** for logging, with the server as the source of truth (refetch on settle, rollback on error).
- **Migrations, not `create_all`**: the container applies Alembic migrations on start.

## Known limits and roadmap

- **Single user, no auth.** The API is open and all data belongs to one implicit user. Next step: users table, JWT/refresh auth, `user_id` on every row, per-user queries (the service layer is the only place that needs to change). Until then, keep `ENABLE_DEMO=false` and don't expose a deployment publicly.
- Browser notifications only fire while the app is open; true background push needs a service worker and push server (PWA).
- Ideas: habit stacking, accountability buddy, weekly email summary, installable PWA, TypeScript migration of the frontend.

## Project layout

```
backend/    FastAPI app, Alembic migrations, pytest suite, Dockerfile
frontend/   React app (Vite), vitest suite, nginx config, Dockerfile
docs/       architecture decisions, screenshots
.github/    CI, image publishing, Dependabot
docker-compose.yml   db + api + web
Makefile             common dev commands
```

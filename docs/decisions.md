# Architecture decisions

Short records of the choices that shaped the project: what was decided, why, and what it costs.

## 1. FastAPI + SQLAlchemy 2.0 + Alembic (not Prisma)

**Decision:** Python backend with SQLAlchemy and Alembic on PostgreSQL.
**Why:** Prisma is a Node-first ORM; its Python client is not actively maintained. SQLAlchemy + Alembic is the standard, well-supported pairing for FastAPI, with typed `Mapped[...]` models and reviewable migrations. FastAPI also generates the OpenAPI spec and Swagger UI from the same Pydantic types that validate requests.
**Cost:** schema and migration live in Python, so the frontend cannot share types automatically (an OpenAPI client generator is a possible later step).

## 2. A pure domain layer

**Decision:** streak, completion, insight and motivation logic lives in `app/domain` as pure functions that take plain data and a `today` argument.
**Why:** they are the hardest rules to get right (rest days, grace misses, avoid-habits, "today is pending"). Keeping them free of the database and HTTP means they are tested in milliseconds with plain dataclasses, and services stay thin.
**Cost:** services load data into dictionaries before calling the domain, which is fine at this scale (one user's history).

## 3. The client sends "today"

**Decision:** endpoints that depend on the current day accept `?today=YYYY-MM-DD`; dates are stored as `DATE`, never as UTC timestamps.
**Why:** a log made at 11:50 pm in Mumbai must belong to that local day. The server cannot know the user's timezone; the browser does. The server only rejects logs more than a day in the future.
**Cost:** the caller could pass a wrong date. Acceptable for a personal tracker; with accounts, a stored timezone per user would replace the parameter.

## 4. The server owns the timer

**Decision:** `timer_sessions` stores `started_at`; elapsed time is always derived from timestamps (the response includes `server_now` so the client can correct clock skew).
**Why:** a counter in the browser dies with the tab and drifts when background tabs are throttled. A start timestamp survives reloads and shows on any device.

## 5. Atomic increments

**Decision:** `POST …/increment` takes the row lock (`SELECT … FOR UPDATE`) and retries once if a concurrent request creates the row first (unique constraint on `habit_id, date`).
**Why:** read-modify-write from the client loses updates when someone taps quickly. A test fires 40 parallel increments at Postgres and expects exactly 40.

## 6. TanStack Query with optimistic updates

**Decision:** server state is cached and refetched by TanStack Query; logging updates the screen immediately, then refetches (rollback on error).
**Why:** it removes hand-written loading/error/cache code and keeps one source of truth, the server. The small `derive()` function that mirrors the completion rule is used only for the optimistic frame and is overwritten by the server's answer.

## 7. Migrations are the schema; drift is a test failure

**Decision:** the app never calls `create_all` in production. The container runs `alembic upgrade head` before starting. A test (and a CI step, `alembic check`) fails if the migration and the models disagree.
**Why:** schema changes must be reviewable and repeatable.

## 8. Single-user scope (known gap)

**Decision:** no authentication in v1.
**Why:** it keeps the first version focused on the domain. The cost is explicit in the README: do not expose a deployment publicly without adding auth. The layering means auth touches routes (dependency), models (`user_id`) and services (scoping), not the domain.

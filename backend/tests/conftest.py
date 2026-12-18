"""Tests run against SQLite in memory by default. Set TEST_DATABASE_URL to run the very same
suite against PostgreSQL (CI does both)."""

import os

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.db.base import Base
from app.main import create_app


@pytest.fixture
def app():
    url = os.environ.get("TEST_DATABASE_URL", "sqlite://")
    app = create_app(Settings(database_url=url, enable_demo=True, log_level="WARNING"))
    Base.metadata.drop_all(app.state.engine)
    Base.metadata.create_all(app.state.engine)
    yield app
    Base.metadata.drop_all(app.state.engine)
    app.state.engine.dispose()


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c


@pytest.fixture
def db(app):
    with app.state.session_factory() as session:
        yield session


@pytest.fixture
def make_habit(client):
    def _make(**overrides):
        body = {"name": "Gym", "type": "check", "created_on": "2026-01-01"} | overrides
        r = client.post("/api/habits", json=body)
        assert r.status_code == 201, r.text
        return r.json()

    return _make

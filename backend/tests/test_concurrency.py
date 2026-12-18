"""Rapid taps must never lose or double-count an increment. Needs a real database with row
locking, so it runs only when TEST_DATABASE_URL points at PostgreSQL (CI does)."""

import os
from concurrent.futures import ThreadPoolExecutor

import pytest

pytestmark = pytest.mark.skipif(
    not os.environ.get("TEST_DATABASE_URL", "").startswith("postgres"),
    reason="needs PostgreSQL",
)


def test_parallel_increments_are_all_counted(client, make_habit):
    habit = make_habit(type="count", target=100)
    url = f"/api/habits/{habit['id']}/logs/2026-03-18/increment"

    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(lambda _: client.post(url, json={"delta": 1}), range(40)))

    assert all(r.status_code == 200 for r in results)
    day = client.get("/api/days/2026-03-18", params={"today": "2026-03-18"}).json()
    assert day["items"][0]["value"] == 40

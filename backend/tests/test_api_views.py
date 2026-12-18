from datetime import date, timedelta

TODAY = date(2026, 3, 18)


def ago(n):
    return (TODAY - timedelta(days=n)).isoformat()


def log(client, habit_id, day, value):
    r = client.put(f"/api/habits/{habit_id}/logs/{day}", json={"value": value})
    assert r.status_code == 200, r.text


def day_view(client, day=None):
    day = day or TODAY.isoformat()
    r = client.get(f"/api/days/{day}", params={"today": TODAY.isoformat()})
    assert r.status_code == 200, r.text
    return r.json()


def test_day_view_for_empty_account(client):
    d = day_view(client)
    assert d["items"] == [] and d["completion"] is None
    assert d["message"]["icon"] == "🌱" and d["is_today"] is True


def test_day_view_reports_progress_streak_and_message(client, make_habit):
    h = make_habit(type="count", target=8, unit="glasses")
    for n in range(1, 6):
        log(client, h["id"], ago(n), 8)
    log(client, h["id"], TODAY.isoformat(), 4)

    d = day_view(client)
    item = d["items"][0]
    assert item["value"] == 4 and item["done"] is False and item["progress"] == 0.5
    assert item["streak"] == {"current": 5, "longest": 5, "at_risk": False}
    assert d["completion"] == {"done": 0, "total": 1, "ratio": 0.0}
    assert d["message"] is not None

    # a past day carries no motivational message and hides habits that didn't exist yet
    past = day_view(client, ago(2))
    assert past["message"] is None and past["is_today"] is False
    assert day_view(client, "2025-12-31")["items"] == []


def test_streak_milestone_badge(client, make_habit):
    h = make_habit()
    for n in range(0, 8):
        log(client, h["id"], ago(n), 1)
    item = day_view(client)["items"][0]
    assert item["streak"]["current"] == 8 and item["milestone"] == 7


def test_calendar_all_and_single_habit(client, make_habit):
    gym = make_habit()
    make_habit(name="Read", type="count", target=2)
    log(client, gym["id"], ago(1), 1)
    r = client.get("/api/calendar", params={"start": ago(1), "end": TODAY.isoformat()})
    days = r.json()
    assert [d["done"] for d in days] == [1, 0] and all(d["total"] == 2 for d in days)

    r = client.get("/api/calendar", params={"start": ago(1), "end": ago(0), "habit_id": gym["id"]})
    assert [d["ratio"] for d in r.json()] == [1.0, 0.0]


def test_calendar_validates_range(client):
    r = client.get("/api/calendar", params={"start": "2026-03-18", "end": "2026-03-01"})
    assert r.status_code == 422
    r = client.get("/api/calendar", params={"start": "2024-01-01", "end": "2026-03-18"})
    assert r.status_code == 422


def test_timer_lifecycle_and_rules(client, make_habit, db):
    check = make_habit()
    work = make_habit(name="Deep work", type="duration", target=180)
    today = TODAY.isoformat()

    assert client.get("/api/timer").json() is None
    assert client.post("/api/timer/start", json={"habit_id": check["id"], "date": today}).status_code == 409
    r = client.post("/api/timer/start", json={"habit_id": work["id"], "date": today, "limit_min": 25})
    assert r.status_code == 201 and r.json()["limit_min"] == 25
    assert client.post("/api/timer/start", json={"habit_id": work["id"], "date": today}).status_code == 409
    assert client.get("/api/timer").json()["habit_id"] == work["id"]

    # pretend the session started 42 minutes ago
    from app.models import TimerSession

    session = db.query(TimerSession).one()
    session.started_at = session.started_at - timedelta(minutes=42)
    db.commit()

    stopped = client.post("/api/timer/stop").json()
    assert stopped["minutes_logged"] == 42 and stopped["value"] == 42
    assert client.get("/api/timer").json() is None
    assert client.post("/api/timer/stop").status_code == 404


def test_timer_ignores_accidental_taps_and_can_be_discarded(client, make_habit):
    work = make_habit(name="Deep work", type="duration", target=60)
    client.post("/api/timer/start", json={"habit_id": work["id"], "date": TODAY.isoformat()})
    assert client.post("/api/timer/stop").json()["minutes_logged"] == 0
    client.post("/api/timer/start", json={"habit_id": work["id"], "date": TODAY.isoformat()})
    assert client.delete("/api/timer").status_code == 204
    assert client.delete("/api/timer").status_code == 404


def test_demo_data_produces_insights(client):
    assert client.post("/api/demo", params={"today": TODAY.isoformat()}).json() == {"habits": 7}
    data = client.get("/api/insights", params={"today": TODAY.isoformat()}).json()
    assert data["avg_7d"] is not None and len(data["weekly"]) == 8 and len(data["weekdays"]) == 7
    assert data["insights"] and data["habits"] and data["avg_sleep_minutes"] > 0
    assert data["total_saved"] > 0


def test_demo_can_be_disabled(app, client):
    app.state.settings.enable_demo = False
    assert client.post("/api/demo").status_code == 403


def test_export_import_roundtrip_and_reset(client):
    client.post("/api/demo", params={"today": TODAY.isoformat()})
    backup = client.get("/api/export").json()
    assert len(backup["habits"]) == 7 and backup["logs"]

    assert client.delete("/api/data").status_code == 204
    assert client.get("/api/habits").json() == []

    r = client.post("/api/import", json=backup)
    assert r.status_code == 200 and r.json()["habits"] == 7
    assert client.get("/api/export").json()["logs"].__len__() == len(backup["logs"])


def test_import_rejects_dangling_references_and_keeps_existing_data(client, make_habit):
    make_habit(name="Keep me")
    bad = {"habits": [], "logs": [{"habit_id": "ghost", "date": "2026-03-01", "value": 1}],
           "moods": [], "slips": [], "urges": []}  # fmt: skip
    assert client.post("/api/import", json=bad).status_code == 422
    assert [h["name"] for h in client.get("/api/habits").json()] == ["Keep me"]

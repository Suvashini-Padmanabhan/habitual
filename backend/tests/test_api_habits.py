import pytest

TODAY = "2026-03-18"


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_create_list_update_delete_habit(client, make_habit):
    h = make_habit(name="  Drink water ", type="count", target=8, unit="glasses")
    assert h["name"] == "Drink water"  # trimmed
    assert client.get("/api/habits").json()[0]["id"] == h["id"]

    r = client.put(f"/api/habits/{h['id']}", json={"name": "Water", "type": "count", "target": 10})
    assert r.status_code == 200 and r.json()["target"] == 10 and r.json()["name"] == "Water"

    assert client.delete(f"/api/habits/{h['id']}").status_code == 204
    assert client.get(f"/api/habits/{h['id']}").status_code == 404


@pytest.mark.parametrize(
    "body, field",
    [
        ({"name": "", "type": "check"}, "name"),
        ({"name": "x", "type": "nope"}, "type"),
        ({"name": "x", "type": "count", "target": 0}, "target"),
        ({"name": "x", "type": "count", "target": 5, "days": []}, "days"),
        ({"name": "x", "type": "check", "days": [7]}, "days"),
        ({"name": "x", "type": "check", "reminder": "25:99"}, "reminder"),
    ],
)
def test_validation_errors(client, body, field):
    r = client.post("/api/habits", json=body)
    assert r.status_code == 422
    assert field in r.text


def test_check_habits_always_target_one_and_avoid_habits_run_every_day(client, make_habit):
    assert make_habit(type="check", target=99)["target"] == 1
    avoid = make_habit(name="Smoking", type="avoid", target=0, days=[1])
    assert avoid["days"] == [0, 1, 2, 3, 4, 5, 6]


def test_unknown_habit_returns_structured_404(client):
    r = client.put("/api/habits/missing/logs/2026-03-18", json={"value": 1})
    assert r.status_code == 404
    assert r.json() == {"detail": "Habit not found", "code": "not_found"}


def test_set_and_increment_log(client, make_habit):
    h = make_habit(type="count", target=8)
    url = f"/api/habits/{h['id']}/logs/{TODAY}"
    assert client.post(f"{url}/increment", json={"delta": 1}).json()["value"] == 1
    assert client.post(f"{url}/increment", json={"delta": 2}).json()["value"] == 3
    assert client.post(f"{url}/increment", json={"delta": -10}).json()["value"] == 0  # clamped
    assert client.put(url, json={"value": 8}).json()["value"] == 8
    assert client.put(url, json={"value": -1}).status_code == 422


def test_cannot_log_far_in_the_future(client, make_habit):
    h = make_habit()
    r = client.put(f"/api/habits/{h['id']}/logs/2099-01-01", json={"value": 1})
    assert r.status_code == 422


def test_deleting_a_habit_removes_its_logs(client, make_habit):
    h = make_habit()
    client.put(f"/api/habits/{h['id']}/logs/{TODAY}", json={"value": 1})
    client.delete(f"/api/habits/{h['id']}")
    assert client.get("/api/export").json()["logs"] == []


def test_slips_and_urges_only_for_avoid_habits(client, make_habit):
    check = make_habit()
    r = client.post(f"/api/habits/{check['id']}/slips", json={"date": TODAY, "trigger": "Stress"})
    assert r.status_code == 409

    avoid = make_habit(name="Smoking", type="avoid", target=0)
    base = f"/api/habits/{avoid['id']}"
    assert client.post(f"{base}/slips", json={"date": TODAY, "trigger": "Stress"}).status_code == 201
    assert client.post(f"{base}/slips", json={"date": TODAY, "trigger": "Social"}).status_code == 201
    day = client.get(f"/api/days/{TODAY}", params={"today": TODAY}).json()
    assert day["items"][-1]["value"] == 2 and day["items"][-1]["done"] is False

    assert client.delete(f"{base}/slips/latest", params={"date": TODAY}).status_code == 204
    assert client.get("/api/insights", params={"today": TODAY}).json()["triggers"] == [
        {"trigger": "Stress", "count": 1}
    ]
    assert client.post(f"{base}/urges", json={"date": TODAY}).status_code == 201
    day = client.get(f"/api/days/{TODAY}", params={"today": TODAY}).json()
    assert day["items"][-1]["urges_beaten"] == 1
    assert client.delete(f"{base}/slips/latest", params={"date": "2026-03-01"}).status_code == 404


def test_mood(client):
    assert client.put(f"/api/moods/{TODAY}", json={"value": 4}).json() == {"date": TODAY, "value": 4}
    assert client.put(f"/api/moods/{TODAY}", json={"value": 2}).json()["value"] == 2
    assert client.put(f"/api/moods/{TODAY}", json={"value": 6}).status_code == 422


def test_openapi_docs_are_served_under_api(client):
    assert client.get("/api/docs").status_code == 200
    spec = client.get("/api/openapi.json").json()
    assert "/api/habits" in spec["paths"] and "/api/insights" in spec["paths"]


def test_other_slip_needs_a_reason(client, make_habit):
    habit = make_habit(name="No smoking", type="avoid", target=0, unit="cigarettes")
    base = f"/api/habits/{habit['id']}"
    r = client.post(f"{base}/slips", json={"date": TODAY, "trigger": "Other"})
    assert r.status_code == 422
    r = client.post(
        f"{base}/slips", json={"date": TODAY, "trigger": "Other", "reason": "  Friend's wedding  "}
    )
    assert r.status_code == 201
    assert r.json()["reason"] == "Friend's wedding"
    assert client.post(f"{base}/slips", json={"date": TODAY, "trigger": "Stress"}).json()["reason"] == ""

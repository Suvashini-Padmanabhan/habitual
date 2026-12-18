from datetime import date, timedelta

from app.domain.insights import last_n
from app.domain.motivation import get_message
from app.domain.rules import (
    HabitSpec,
    compute_streaks,
    consistency,
    day_completion,
    is_done,
    js_weekday,
    milestone_for,
    money_saved,
)

TODAY = date(2026, 3, 18)  # a Wednesday


def habit(**kw) -> HabitSpec:
    base = {
        "id": "h", "name": "Gym", "icon": "🏋️", "type": "check", "target": 1, "unit": "",
        "days": tuple(range(7)), "why": "", "reminder": "", "baseline": 0, "cost": 0,
        "created_on": date(2026, 1, 1),
    }  # fmt: skip
    return HabitSpec(**(base | kw))


def logs_for(h, days, value=1.0):
    return {h.id: dict.fromkeys(days, value)}


def ago(n):
    return TODAY - timedelta(days=n)


def test_js_weekday_is_sunday_zero():
    assert js_weekday(TODAY) == 3
    assert js_weekday(date(2026, 3, 15)) == 0  # Sunday


def test_completion_rules_per_type():
    check = habit()
    assert is_done(logs_for(check, [TODAY]), check, TODAY)
    water = habit(type="count", target=8)
    assert not is_done(logs_for(water, [TODAY], 7), water, TODAY)
    assert is_done(logs_for(water, [TODAY], 8), water, TODAY)
    smoke = habit(type="avoid", target=0)
    assert is_done({}, smoke, TODAY)  # nothing logged = clean
    assert not is_done(logs_for(smoke, [TODAY], 1), smoke, TODAY)


def test_streak_counts_days_and_treats_today_as_pending():
    h = habit()
    past = [ago(i) for i in range(1, 6)]
    assert compute_streaks(logs_for(h, past), h, TODAY).current == 5
    assert compute_streaks(logs_for(h, [*past, TODAY]), h, TODAY).current == 6


def test_one_miss_is_forgiven_two_in_a_row_reset():
    h = habit()
    one_miss = logs_for(h, [ago(6), ago(5), ago(4), ago(3), ago(1)])  # missed day -2
    assert compute_streaks(one_miss, h, TODAY).current == 5
    two_miss = logs_for(h, [ago(6), ago(5), ago(4), ago(3)])  # missed days -2 and -1
    s = compute_streaks(two_miss, h, TODAY)
    assert (s.current, s.longest) == (0, 4)


def test_at_risk_after_a_single_recent_miss():
    h = habit()
    assert compute_streaks(logs_for(h, [ago(3), ago(2)]), h, TODAY).at_risk


def test_rest_days_never_break_a_streak():
    h = habit(days=(1, 3, 5))  # Mon Wed Fri
    logs = logs_for(h, [date(2026, 3, 11), date(2026, 3, 13), date(2026, 3, 16), TODAY])
    assert compute_streaks(logs, h, TODAY).current == 4


def test_avoid_habits_are_strict():
    h = habit(type="avoid", target=0, created_on=ago(10))
    s = compute_streaks(logs_for(h, [ago(4)], 1), h, TODAY)
    assert (s.current, s.longest) == (4, 6)  # clean days -3..0, and -10..-5 before the slip


def test_avoid_streak_resets_when_slipping_today():
    h = habit(type="avoid", target=0, created_on=ago(10))
    assert compute_streaks(logs_for(h, [TODAY], 1), h, TODAY).current == 0


def test_day_completion_ignores_unscheduled_habits():
    a, b = habit(id="a"), habit(id="b", days=(0,))  # b only on Sundays
    c = day_completion([a, b], {"a": {TODAY: 1}}, TODAY)
    assert (c.done, c.total, c.ratio) == (1, 1, 1.0)
    assert day_completion([b], {}, TODAY) is None


def test_consistency_excludes_unfinished_today():
    h = habit()
    assert consistency(logs_for(h, [ago(i) for i in range(1, 10)]), h, TODAY, 10) == 100


def test_money_saved_is_baseline_minus_actual():
    h = habit(type="avoid", target=0, baseline=10, cost=0.5, created_on=ago(1))
    assert money_saved({}, h, TODAY) == 10  # 2 days * 10 * 0.5


def test_milestones():
    assert [milestone_for(n) for n in (0, 6, 7, 29, 30, 120, 400)] == [None, None, 7, 7, 30, 100, 365]


def test_last_n_days_are_ascending_and_end_today():
    days = last_n(TODAY, 3)
    assert days == [ago(2), ago(1), TODAY]


def test_motivation_prefers_celebration_then_streak_risk():
    h = habit()
    icon, _ = get_message([h], logs_for(h, [TODAY]), TODAY)
    assert icon == "🎉"
    icon, text = get_message([h], logs_for(h, [ago(3), ago(2)]), TODAY)
    assert icon == "⚠️" and "Gym" in text
    assert get_message([], {}, TODAY)[0] == "🌱"

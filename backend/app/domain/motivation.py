from datetime import date, timedelta

from app.domain.rules import (
    MILESTONES,
    HabitSpec,
    Logs,
    compute_streaks,
    day_completion,
    is_done,
    is_scheduled,
)

QUOTES = (
    "You do not rise to the level of your goals, you fall to the level of your systems.",
    "Small steps every day beat big leaps once in a while.",
    "Never miss twice. One slip is an accident, two is the start of a new habit.",
    "Done is better than perfect. A two-minute version still counts.",
    "Every check-in is a vote for the person you are becoming.",
    "Motivation gets you started. Showing up keeps you going.",
    "Be kind to yourself on slow days. Consistency is a long game.",
)


def get_message(habits: list[HabitSpec], logs: Logs, today: date) -> tuple[str, str]:
    """The single most useful nudge for today, most specific first. Returns (icon, text)."""
    if not habits:
        return "🌱", "Start with one habit and make it tiny. You can always grow it later."

    scheduled = [h for h in habits if is_scheduled(h, today)]
    pending = [h for h in scheduled if h.type != "avoid" and not is_done(logs, h, today)]
    done_now = [h for h in scheduled if is_done(logs, h, today)]

    if scheduled and not pending:
        return (
            "🎉",
            "Everything done for today. This is how identity gets built, one day at a time.",
        )

    for h in habits:
        s = compute_streaks(logs, h, today)
        if s.current in MILESTONES and is_done(logs, h, today):
            unit = "days clean" if h.type == "avoid" else "days in a row"
            return "🏆", f"{s.current} {unit} on {h.name}. Remember why you started."

    for h in pending:
        if compute_streaks(logs, h, today).at_risk:
            return (
                "⚠️",
                f"You missed {h.name} yesterday. Do it today and the streak lives on. "
                "Even the smallest version counts.",
            )

    y = day_completion(habits, logs, today - timedelta(days=1))
    if y and y.ratio < 0.5:
        return (
            "🌤️",
            "Yesterday was a tough one, and that is fine. Pick just one habit and start fresh.",
        )

    if done_now and pending:
        return "💪", f"{len(done_now)} down, {len(pending)} to go. Momentum is on your side."

    return "✨", QUOTES[today.timetuple().tm_yday % len(QUOTES)]

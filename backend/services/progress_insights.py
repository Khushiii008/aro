from datetime import date, datetime, timedelta


_GOAL_CONTEXT = {
    "Strength": (
        "Strength context: the log includes load, but load changes alone do not "
        "establish a strength improvement."
    ),
    "Muscle building": (
        "Muscle-building context: sets, reps, and load describe logged sessions, "
        "but do not establish muscle gain."
    ),
    "Endurance": (
        "Endurance context: logged reps and workout days describe training activity, "
        "but these records do not measure endurance change."
    ),
    "General fitness": (
        "General-fitness context: these logs show recorded workouts, not overall fitness."
    ),
    "Flexibility": (
        "Flexibility context: workout logs do not include flexibility measures, "
        "so change toward this goal cannot be assessed."
    ),
}


def _logged_date(value: object) -> date | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
    except ValueError:
        return None


def _valid_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _consistency_insight(
    workout_history: list[dict], profile: dict, today: date
) -> str:
    start = today - timedelta(days=27)
    dated_records = [
        (_logged_date(record.get("logged_at")), record)
        for record in workout_history
        if isinstance(record, dict)
    ]
    valid_dates = [logged for logged, _ in dated_records if logged is not None]
    if not valid_dates:
        return "There is not enough dated workout history to assess consistency yet."

    recent_days = {logged for logged in valid_dates if start <= logged <= today}
    if not recent_days:
        return (
            f"No workouts are recorded from {start.isoformat()} through "
            f"{today.isoformat()}, so recent weekly consistency cannot be assessed."
        )

    target = profile.get("target_workout_days_per_week")
    count = len(recent_days)
    if type(target) is not int or not 1 <= target <= 7:
        return (
            f"You logged {count} distinct workout days from {start.isoformat()} "
            f"through {today.isoformat()}. Set a weekly target to compare consistency."
        )

    expected = target * 4
    comparison = "met or exceeded" if count >= expected else "below"
    return (
        f"From {start.isoformat()} through {today.isoformat()}, you logged "
        f"{count} distinct workout days. Your target is {target} days per week "
        f"({expected} over four weeks); recorded consistency is {comparison} that target."
    )


def _performance_insights(workout_history: list[dict]) -> list[str]:
    entries_by_exercise = {}
    for record in workout_history:
        if not isinstance(record, dict):
            continue
        exercise = record.get("exercise")
        logged = _logged_date(record.get("logged_at"))
        if not isinstance(exercise, str) or not exercise.strip() or logged is None:
            continue
        entries_by_exercise.setdefault(exercise.strip().casefold(), []).append(
            (logged, record)
        )

    comparisons = []
    for entries in entries_by_exercise.values():
        if len(entries) < 2:
            continue
        entries.sort(key=lambda item: (item[0], item[1].get("id", 0) or 0))
        first_date, first = entries[0]
        last_date, last = entries[-1]
        exercise = last.get("exercise", "Exercise").strip()
        changes = []
        for field, label, unit in (
            ("sets", "sets", ""),
            ("reps", "reps per set", ""),
            ("weight_kg", "load", " kg"),
        ):
            old_value = first.get(field)
            new_value = last.get(field)
            if _valid_number(old_value) and _valid_number(new_value) and old_value != new_value:
                changes.append(f"{label} {old_value:g}{unit} to {new_value:g}{unit}")

        if changes:
            detail = ", ".join(changes)
            comparisons.append(
                f"For {exercise}, recorded {detail} between {first_date.isoformat()} "
                f"and {last_date.isoformat()}. This describes logged workouts only."
            )
        else:
            comparisons.append(
                f"For {exercise}, recorded sets, reps, and load are unchanged between "
                f"{first_date.isoformat()} and {last_date.isoformat()}."
            )

    if not comparisons:
        return [
            "There are not yet two dated entries for the same exercise to compare "
            "recorded performance over time."
        ]
    return comparisons[:3]


def generate_progress_insights(
    workout_history: list[dict],
    profile: dict | None,
    today: date | None = None,
) -> dict:
    """Summarize recorded consistency and exercise changes without inference."""
    history = workout_history if isinstance(workout_history, list) else []
    member_profile = profile if isinstance(profile, dict) else {}
    current_date = today if isinstance(today, date) else date.today()

    goal = member_profile.get("primary_goal")
    goal_context = _GOAL_CONTEXT.get(
        goal,
        "Insights are based on recorded workouts only; set a primary goal for goal-specific context.",
    )
    experience = member_profile.get("experience_level")
    if experience in ("Beginner", "Intermediate", "Advanced"):
        experience_context = (
            f"Your profile lists {experience.lower()} experience; these summaries still "
            "describe logged sessions and do not rate fitness."
        )
    else:
        experience_context = None

    return {
        "consistency": _consistency_insight(history, member_profile, current_date),
        "performance": _performance_insights(history),
        "goal_context": goal_context,
        "experience_context": experience_context,
    }
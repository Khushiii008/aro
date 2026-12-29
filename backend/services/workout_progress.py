"""Helpers for preparing member-scoped workout progress views."""

from backend.utils.exercises import exercise_key, normalize_exercise_name


def get_exercise_options(workout_history: list[dict]) -> list[str]:
    """Return distinct non-empty exercise names from a member's history."""
    if not isinstance(workout_history, list):
        return []

    exercises = {}
    for record in workout_history:
        if not isinstance(record, dict):
            continue
        exercise = record.get("exercise")
        if isinstance(exercise, str) and exercise.strip():
            label = normalize_exercise_name(exercise)
            exercises.setdefault(exercise_key(label), label)
    return sorted(exercises.values(), key=str.casefold)


def build_weight_chart_data(
    workout_history: list[dict], selected_exercise: str
) -> list[dict]:
    """Return recorded weights for one exercise in chronological order."""
    if not isinstance(workout_history, list) or not isinstance(selected_exercise, str):
        return []

    chart_data = []
    for record in workout_history:
        if not isinstance(record, dict):
            continue
        exercise = record.get("exercise")
        logged_at = record.get("logged_at")
        weight_kg = record.get("weight_kg")
        if (
            isinstance(exercise, str)
            and exercise_key(exercise) == exercise_key(selected_exercise)
            and logged_at
            and isinstance(weight_kg, (int, float))
            and not isinstance(weight_kg, bool)
        ):
            chart_data.append(
                {
                    "logged_at": logged_at,
                    "weight_kg": weight_kg,
                    "id": record.get("id", 0),
                }
            )

    chart_data.sort(key=lambda row: (str(row["logged_at"]), row["id"] or 0))
    return [
        {"logged_at": row["logged_at"], "weight_kg": row["weight_kg"]}
        for row in chart_data
    ]


def get_recent_workouts(workout_history: list[dict], limit: int = 10) -> list[dict]:
    """Return the newest records from history already ordered newest first."""
    if not isinstance(workout_history, list) or type(limit) is not int or limit < 1:
        return []
    return [record for record in workout_history[:limit] if isinstance(record, dict)]

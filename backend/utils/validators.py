import math

from backend.utils.exercises import exercise_key


def validate_workout_data(data: dict) -> dict:
    """Validate parsed workout fields and report invalid and missing values."""
    fields = ("exercise", "sets", "reps", "weight_kg")
    missing_fields = []
    errors = {}

    for field in fields:
        value = data.get(field)
        if value is None:
            missing_fields.append(field)
            continue

        if field == "exercise":
            if not isinstance(value, str) or not exercise_key(value):
                errors[field] = "must contain a non-empty exercise name"
        elif field in ("sets", "reps"):
            if type(value) is not int or value <= 0:
                errors[field] = "must be a positive integer"
        elif (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or value < 0
            or isinstance(value, float) and not math.isfinite(value)
        ):
            errors[field] = "must be a non-negative number"

    return {
        "is_valid": not errors,
        "is_complete": not missing_fields,
        "missing_fields": missing_fields,
        "errors": errors,
    }

UNUSUALLY_HIGH_WEIGHT_KG = 500
LARGE_WEIGHT_INCREASE_MULTIPLIER = 3
MIN_LARGE_WEIGHT_INCREASE_KG = 50


def assess_weight_entry(workout_data: dict, workout_history: list[dict]) -> dict:
    """Return soft warnings for unusually high or sharply increased weights."""
    if not isinstance(workout_data, dict):
        return {"is_suspicious": False, "reasons": [], "previous_weight_kg": None}

    exercise = workout_data.get("exercise")
    weight_kg = workout_data.get("weight_kg")
    if (
        not isinstance(exercise, str)
        or isinstance(weight_kg, bool)
        or not isinstance(weight_kg, (int, float))
        or weight_kg < 0
    ):
        return {"is_suspicious": False, "reasons": [], "previous_weight_kg": None}

    previous_weight = None
    if isinstance(workout_history, list):
        for record in workout_history:
            if not isinstance(record, dict):
                continue
            previous_exercise = record.get("exercise")
            previous = record.get("weight_kg")
            if (
                isinstance(previous_exercise, str)
                and exercise_key(previous_exercise) == exercise_key(exercise)
                and isinstance(previous, (int, float))
                and not isinstance(previous, bool)
                and previous >= 0
            ):
                previous_weight = previous
                break

    reasons = []
    if weight_kg >= UNUSUALLY_HIGH_WEIGHT_KG:
        reasons.append("The entered weight is unusually high.")
    if (
        previous_weight is not None
        and weight_kg >= previous_weight * LARGE_WEIGHT_INCREASE_MULTIPLIER
        and weight_kg - previous_weight >= MIN_LARGE_WEIGHT_INCREASE_KG
    ):
        reasons.append(
            f"This is a large increase from the previous {exercise} entry "
            f"({previous_weight:g} kg)."
        )

    return {
        "is_suspicious": bool(reasons),
        "reasons": reasons,
        "previous_weight_kg": previous_weight,
    }


def weight_confirmation_required(
    workout_data: dict, workout_history: list[dict], confirmed: bool = False
) -> bool:
    """Whether a suspicious weight still needs explicit member confirmation."""
    return not confirmed and assess_weight_entry(workout_data, workout_history)["is_suspicious"]

FITNESS_GOALS = (
    "Strength",
    "Muscle building",
    "Endurance",
    "General fitness",
    "Flexibility",
)
FITNESS_EXPERIENCE_LEVELS = ("Beginner", "Intermediate", "Advanced")
FITNESS_EQUIPMENT_OPTIONS = ("Gym", "Home equipment", "Bodyweight")


def validate_fitness_profile(profile: dict) -> dict:
    """Validate optional member fitness profile fields."""
    errors = {}
    if not isinstance(profile, dict):
        return {"is_valid": False, "errors": {"profile": "must be a dictionary"}}

    primary_goal = profile.get("primary_goal")
    if primary_goal not in (None, "") and primary_goal not in FITNESS_GOALS:
        errors["primary_goal"] = "must be one of the supported fitness goals"

    experience_level = profile.get("experience_level")
    if experience_level not in (None, "") and experience_level not in FITNESS_EXPERIENCE_LEVELS:
        errors["experience_level"] = "must be Beginner, Intermediate, or Advanced"

    target_days = profile.get("target_workout_days_per_week")
    if target_days is not None and (type(target_days) is not int or not 1 <= target_days <= 7):
        errors["target_workout_days_per_week"] = "must be an integer from 1 to 7"

    duration = profile.get("preferred_workout_duration_minutes")
    if duration is not None and (type(duration) is not int or duration <= 0):
        errors["preferred_workout_duration_minutes"] = "must be a positive integer"

    equipment = profile.get("available_equipment")
    if equipment is not None:
        if (
            not isinstance(equipment, list)
            or any(item not in FITNESS_EQUIPMENT_OPTIONS for item in equipment)
            or len(equipment) != len(set(equipment))
        ):
            errors["available_equipment"] = "must contain unique supported equipment options"

    return {"is_valid": not errors, "errors": errors}

from backend.database.operations import get_workout_history
from backend.routes.profile import get_fitness_profile
from backend.services.coaching import (
    explain_coaching_decision,
    select_coaching_language,
)
from backend.services.safety import assess_safety
from backend.services.workout_engine import evaluate_workout
from backend.utils.exercises import normalize_exercise_name
from backend.utils.validators import validate_workout_data


def review_manual_workout(workout_data: dict, pain_note: str = "") -> dict:
    """Validate manual details and apply the shared deterministic safety check."""
    if not isinstance(workout_data, dict):
        raise ValueError("Workout data must be a dictionary")
    if not isinstance(pain_note, str):
        pain_note = ""

    exercise = workout_data.get("exercise")
    normalized_data = dict(workout_data)
    if isinstance(exercise, str):
        normalized_data["exercise"] = normalize_exercise_name(exercise)
    safety_text = " ".join(
        part.strip()
        for part in (exercise, pain_note)
        if isinstance(part, str) and part.strip()
    )
    return {
        "transcript": pain_note.strip(),
        "safety_text": safety_text,
        "workout_data": normalized_data,
        "validation_result": validate_workout_data(normalized_data),
        "safety_result": assess_safety(safety_text),
        "source": "manual",
    }


def get_workout_coaching(
    authenticated_user: dict,
    current_workout: dict,
    safety_result: dict,
    transcript: str | None = None,
    language_code: str | None = None,
    language_probability: float | None = None,
) -> dict:
    """Return a member-scoped decision and its localized explanation."""
    if not isinstance(authenticated_user, dict) or authenticated_user.get("role") != "member":
        raise PermissionError("Workout coaching is available to members only")

    member_id = authenticated_user.get("id")
    if type(member_id) is not int or member_id <= 0:
        raise ValueError("A valid authenticated member ID is required")

    history = get_workout_history(member_id)
    try:
        profile = get_fitness_profile(authenticated_user)
    except Exception:
        profile = None
    decision = evaluate_workout(current_workout, history, safety_result)
    language = select_coaching_language(
        language_code,
        language_probability,
        transcript,
    )
    return {
        "decision": decision,
        "explanation": explain_coaching_decision(decision, language, profile),
        "language": language,
        "tts_language_code": "en-IN" if language == "english" else "hi-IN",
    }

def get_member_workout_history(authenticated_user: dict) -> list[dict]:
    """Return workout history only for the authenticated member."""
    if not isinstance(authenticated_user, dict) or authenticated_user.get("role") != "member":
        raise PermissionError("Workout history is available to members only")

    member_id = authenticated_user.get("id")
    if type(member_id) is not int or member_id <= 0:
        raise ValueError("A valid authenticated member ID is required")

    return get_workout_history(member_id)

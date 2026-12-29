from backend.utils.validators import validate_workout_data
from backend.utils.exercises import exercise_key


PAUSE_PROGRESSION = "pause_progression"
MORE_DATA_NEEDED = "more_data_needed"
MAINTAIN_CURRENT_LOAD = "maintain_current_load"


def _decision(name: str, reason: str) -> dict:
    return {
        "decision": name,
        "progression_allowed": False,
        "reason": reason,
    }


def evaluate_workout(
    current_workout: dict,
    workout_history: list[dict],
    safety_result: dict,
) -> dict:
    """Make a conservative, deterministic decision about workout progression."""
    if isinstance(safety_result, dict):
        if safety_result.get("requires_safety_review") is True:
            return _decision(
                PAUSE_PROGRESSION,
                "Pain was reported, so progression is paused for safety review.",
            )
        if type(safety_result.get("requires_safety_review")) is not bool:
            return _decision(
                MORE_DATA_NEEDED,
                "A reliable safety result is needed before coaching.",
            )
    else:
        return _decision(
            MORE_DATA_NEEDED,
            "A reliable safety result is needed before coaching.",
        )

    if not isinstance(current_workout, dict):
        return _decision(
            MORE_DATA_NEEDED,
            "Complete and valid workout information is needed before coaching.",
        )
    validation = validate_workout_data(current_workout)
    if not validation["is_valid"] or not validation["is_complete"]:
        return _decision(
            MORE_DATA_NEEDED,
            "Complete and valid workout information is needed before coaching.",
        )

    if not isinstance(workout_history, list) or not workout_history:
        return _decision(
            MORE_DATA_NEEDED,
            "More history for this exercise is needed before coaching.",
        )

    exercise = exercise_key(current_workout["exercise"])
    has_matching_history = any(
        isinstance(record, dict)
        and isinstance(record.get("exercise"), str)
        and exercise_key(record["exercise"]) == exercise
        for record in workout_history
    )
    if not has_matching_history:
        return _decision(
            MORE_DATA_NEEDED,
            "More history for this exercise is needed before coaching.",
        )

    return _decision(
        MAINTAIN_CURRENT_LOAD,
        "There is not reliable performance feedback to justify changing the load.",
    )

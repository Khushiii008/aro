from backend.routes.profile import get_fitness_profile
from backend.routes.workout import get_member_workout_history
from backend.services.progress_insights import (
    generate_long_term_summary,
    generate_progress_insights,
)


def get_member_progress(authenticated_user: dict, safety_result: dict | None = None) -> dict:
    """Return authenticated member history and insights derived from that history."""
    history = get_member_workout_history(authenticated_user)
    try:
        profile = get_fitness_profile(authenticated_user)
    except Exception:
        profile = None

    insights = generate_progress_insights(history, profile)
    return {
        "history": history,
        "insights": insights,
        "long_term_summary": generate_long_term_summary(
            insights, profile, safety_result
        ),
    }
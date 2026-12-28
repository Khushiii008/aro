from backend.routes.profile import get_fitness_profile
from backend.routes.workout import get_member_workout_history
from backend.services.progress_insights import generate_progress_insights


def get_member_progress(authenticated_user: dict) -> dict:
    """Return authenticated member history and insights derived from that history."""
    history = get_member_workout_history(authenticated_user)
    try:
        profile = get_fitness_profile(authenticated_user)
    except Exception:
        profile = None

    return {
        "history": history,
        "insights": generate_progress_insights(history, profile),
    }
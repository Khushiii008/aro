from datetime import date, datetime

from backend.services.inactivity import get_inactivity_status
from backend.services.performance_trends import (
    analyze_performance_trends,
    detect_stalled_progress,
)
from backend.services.workout_consistency import track_workout_consistency
from backend.utils.exercises import exercise_key, normalize_exercise_name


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


def _performance_insights(workout_history: list[dict]) -> list[str]:
    entries_by_exercise = {}
    for record in workout_history:
        if not isinstance(record, dict):
            continue
        exercise = record.get("exercise")
        logged = _logged_date(record.get("logged_at"))
        if not isinstance(exercise, str) or not exercise.strip() or logged is None:
            continue
        entries_by_exercise.setdefault(exercise_key(exercise), []).append(
            (logged, record)
        )

    comparisons = []
    for entries in entries_by_exercise.values():
        if len(entries) < 2:
            continue
        entries.sort(key=lambda item: (item[0], item[1].get("id", 0) or 0))
        first_date, first = entries[0]
        last_date, last = entries[-1]
        exercise = normalize_exercise_name(last.get("exercise", "Exercise"))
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

    performance_trends = analyze_performance_trends(history, member_profile)
    stalled_progress = detect_stalled_progress(performance_trends, member_profile)
    weekly_consistency = track_workout_consistency(
        history, member_profile.get("target_workout_days_per_week"), current_date
    )
    return {
        "consistency": weekly_consistency["summary"],
        "weekly_consistency": weekly_consistency,
        "performance": _performance_insights(history),
        "performance_trends": performance_trends,
        "stalled_progress": stalled_progress,
        "inactivity": get_inactivity_status(history, member_profile, current_date),
        "goal_context": goal_context,
        "experience_context": experience_context,
    }

def generate_long_term_summary(
    insights: dict | None,
    profile: dict | None,
    safety_result: dict | None = None,
) -> dict:
    """Prioritize existing recorded insights into a concise member summary."""
    if isinstance(safety_result, dict) and safety_result.get("requires_safety_review") is True:
        return {
            "summary": (
                "Pain was reported, so the existing safety review takes priority. "
                "Workout progression remains paused; this long-term summary does not override that pause."
            ),
            "positive_patterns": [],
            "areas_to_watch": [],
            "profile_context": None,
            "safety_priority": True,
            "limited_data": False,
        }

    if not isinstance(insights, dict):
        return {
            "summary": "Long-term feedback is unavailable because progress insights could not be loaded.",
            "positive_patterns": [],
            "areas_to_watch": [],
            "profile_context": None,
            "safety_priority": False,
            "limited_data": True,
        }

    member_profile = profile if isinstance(profile, dict) else {}
    positive = []
    attention = []
    weekly = insights.get("weekly_consistency")
    if isinstance(weekly, dict):
        pattern = weekly.get("pattern")
        if pattern == "consistent":
            positive.append("Your completed weeks show consistent recorded workout-day counts.")
        elif pattern == "improving":
            positive.append("Your recorded workout days have increased across recent completed weeks.")
        elif pattern == "declining":
            attention.append("Fewer workout days appear in recent completed logs; unlogged activity may not be represented.")
        elif pattern == "irregular":
            attention.append("Recorded workout days vary across recent completed weeks; missing logs do not confirm missed workouts.")

    trends = insights.get("performance_trends")
    trends = trends if isinstance(trends, list) else []
    improving = [item for item in trends if isinstance(item, dict) and item.get("trend") == "improving"]
    declining = [item for item in trends if isinstance(item, dict) and item.get("trend") == "declining"]
    for item in improving[:2]:
        positive.append(
            f"{item.get('exercise', 'An exercise')} has higher recorded performance markers in recent sessions."
        )
    for item in declining[:2]:
        attention.append(
            f"{item.get('exercise', 'An exercise')} has lower recorded markers in recent sessions; the logs do not explain why."
        )

    inactivity = insights.get("inactivity")
    if isinstance(inactivity, dict) and inactivity.get("status") in (
        "moderate_gap",
        "extended_gap",
    ):
        gap = "extended" if inactivity["status"] == "extended_gap" else "moderate"
        days = inactivity.get("days_since_last_workout")
        if type(days) is int:
            attention.insert(
                0,
                f"There is a {gap} gap in recorded workouts ({days} days since the last logged date); this may not include unlogged activity.",
            )

    stalled = insights.get("stalled_progress")
    stalled_items = stalled.get("items", []) if isinstance(stalled, dict) else []
    for item in stalled_items:
        if isinstance(item, dict) and item.get("status") == "possible_plateau":
            attention.append(
                f"{item.get('exercise', 'An exercise')} has stable recorded measures across sessions, which may indicate a plateau in the log."
            )

    positive = positive[:2]
    attention = attention[:2]
    if positive and attention:
        summary = f"What is going well: {positive[0]} What may need attention: {attention[0]}"
    elif positive:
        summary = f"What is going well: {positive[0]}"
    elif attention:
        summary = f"What may need attention: {attention[0]}"
    else:
        summary = "There is not enough comparable history yet to identify a clear long-term pattern."

    profile_parts = []
    goal = member_profile.get("primary_goal")
    experience = member_profile.get("experience_level")
    target = member_profile.get("target_workout_days_per_week")
    if isinstance(goal, str) and goal:
        profile_parts.append(f"goal: {goal}")
    if isinstance(experience, str) and experience:
        profile_parts.append(f"experience: {experience}")
    if type(target) is int:
        profile_parts.append(f"weekly target: {target} days")
    profile_context = (
        "Profile context used: " + ", ".join(profile_parts) + "."
        if profile_parts
        else "No goal or experience profile is set; feedback uses recorded workout data only."
    )
    limited_data = not positive and not attention
    return {
        "summary": summary,
        "positive_patterns": positive,
        "areas_to_watch": attention,
        "profile_context": profile_context,
        "safety_priority": False,
        "limited_data": limited_data,
    }

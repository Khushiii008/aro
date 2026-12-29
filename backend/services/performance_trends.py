from datetime import datetime, timezone
from math import isfinite
from statistics import median

from backend.utils.exercises import exercise_key, normalize_exercise_name


_MIN_SESSIONS = 6


def _logged_at(value: object) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        logged = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if logged.tzinfo is not None:
        logged = logged.astimezone(timezone.utc).replace(tzinfo=None)
    return logged


def _metric_value(record: dict, metric: str) -> int | float | None:
    value = record.get(metric)
    if metric in ("sets", "reps"):
        return value if type(value) is int and value > 0 else None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not isfinite(value) or value < 0:
        return None
    return value


def _direction(earlier: float, recent: float, metric: str) -> str:
    delta = recent - earlier
    threshold = max(1.0, abs(earlier) * 0.05) if metric == "weight_kg" else 1.0
    if delta >= threshold:
        return "up"
    if delta <= -threshold:
        return "down"
    return "stable"


def _metric_comparisons(sessions: list[dict]) -> dict:
    midpoint = len(sessions) // 2
    earlier_sessions = sessions[:midpoint]
    recent_sessions = sessions[midpoint:]
    comparisons = {}
    for metric in ("weight_kg", "sets", "reps"):
        earlier_values = [
            value for row in earlier_sessions
            if (value := _metric_value(row, metric)) is not None
        ]
        recent_values = [
            value for row in recent_sessions
            if (value := _metric_value(row, metric)) is not None
        ]
        if len(earlier_values) < 3 or len(recent_values) < 3:
            comparisons[metric] = None
            continue
        earlier_median = median(earlier_values)
        recent_median = median(recent_values)
        spread_limit = (
            max(5.0, abs(earlier_median) * 0.25, abs(recent_median) * 0.25)
            if metric == "weight_kg"
            else max(2.0, abs(earlier_median) * 0.25, abs(recent_median) * 0.25)
        )
        consistent_spread = all(
            max(values) - min(values) <= spread_limit
            for values in (earlier_values, recent_values)
        )
        comparisons[metric] = {
            "earlier_median": earlier_median,
            "recent_median": recent_median,
            "direction": _direction(earlier_median, recent_median, metric),
            "consistent_spread": consistent_spread,
        }
    return comparisons


def _classify_trend(comparisons: dict, goal: str | None) -> str:
    if goal == "Flexibility":
        return "goal_not_measurable"
    relevant = ("sets", "reps") if goal == "Endurance" else ("weight_kg", "sets", "reps")
    available = [comparisons[metric] for metric in relevant if comparisons[metric] is not None]
    if goal == "Strength":
        if comparisons["weight_kg"] is None or not any(
            comparisons[metric] is not None for metric in ("sets", "reps")
        ):
            return "insufficient_data"
    elif goal == "Endurance" and len(available) < 2:
        return "insufficient_data"
    elif len(available) < 2:
        return "insufficient_data"

    directions = [comparison["direction"] for comparison in available]
    increases = directions.count("up")
    decreases = directions.count("down")
    if increases >= 2 and decreases == 0:
        return "improving"
    if decreases >= 2 and increases == 0:
        return "declining"
    if increases == 0 and decreases == 0:
        return "stable"
    return "mixed"


def _explanation(trend: str, goal: str | None, experience: str | None) -> str:
    descriptions = {
        "improving": "Recent recorded performance markers are higher than earlier sessions.",
        "stable": "Recorded performance markers are broadly stable across the compared sessions.",
        "declining": "Recent recorded performance markers are lower than earlier sessions.",
        "mixed": "Some recorded measures changed while others did not align, so no single clear trend is supported.",
        "insufficient_data": (
            "There is not enough comparable history yet; at least six dated sessions "
            "and repeated values for the relevant measures are needed."
        ),
        "goal_not_measurable": (
            "The logged sets, reps, and load do not measure flexibility, so a flexibility "
            "performance trend cannot be assessed."
        ),
    }
    goal_context = {
        "Strength": "For your strength goal, load is considered alongside sets and reps; load alone is not treated as improvement.",
        "Muscle building": "For muscle building, these logged sets, reps, and loads do not establish muscle gain.",
        "Endurance": "For endurance, this comparison emphasizes sets and reps; the log does not measure endurance capacity.",
        "General fitness": "For general fitness, this describes exercise records and does not rate overall fitness.",
        "Flexibility": "Your current workout records do not contain flexibility measures.",
    }
    parts = [descriptions[trend]]
    if goal in goal_context:
        parts.append(goal_context[goal])
    if experience in ("Beginner", "Intermediate", "Advanced"):
        parts.append(f"Your profile lists {experience.lower()} experience; this is a record summary, not a fitness rating.")
    return " ".join(parts)


def analyze_performance_trends(workout_history: list[dict], profile: dict | None) -> list[dict]:
    """Compare each exercise's earlier and recent recorded session medians."""
    if not isinstance(workout_history, list):
        return []
    member_profile = profile if isinstance(profile, dict) else {}
    goal = member_profile.get("primary_goal")
    experience = member_profile.get("experience_level")
    sessions_by_exercise = {}
    for record in workout_history:
        if not isinstance(record, dict):
            continue
        exercise = record.get("exercise")
        logged = _logged_at(record.get("logged_at"))
        if not isinstance(exercise, str) or not exercise.strip() or logged is None:
            continue
        key = exercise_key(exercise)
        sessions_by_exercise.setdefault(key, []).append((logged, record))

    results = []
    for sessions in sessions_by_exercise.values():
        sessions.sort(key=lambda item: (item[0], item[1].get("id", 0) or 0))
        exercise = normalize_exercise_name(sessions[-1][1]["exercise"])
        records = [record for _, record in sessions]
        comparisons = _metric_comparisons(records) if len(records) >= _MIN_SESSIONS else {
            "weight_kg": None,
            "sets": None,
            "reps": None,
        }
        trend = (
            _classify_trend(comparisons, goal)
            if len(records) >= _MIN_SESSIONS
            else "insufficient_data"
        )
        results.append(
            {
                "exercise": exercise,
                "session_count": len(records),
                "trend": trend,
                "metric_comparisons": comparisons,
                "explanation": _explanation(trend, goal, experience),
            }
        )
    return sorted(results, key=lambda item: exercise_key(item["exercise"]))

def _plateau_explanation(
    status: str, exercise: str, session_count: int, evidence: list[str], goal: str | None, experience: str | None
) -> str:
    if status == "possible_plateau":
        details = ", ".join(evidence)
        message = (
            f"{exercise}: recorded {details} remained relatively stable across "
            f"{session_count} dated sessions. This may be a plateau in the logged measures, "
            "not a conclusion about overall fitness. If useful, you could review consistency, "
            "recovery, or your training approach at your own pace; no weight increase is recommended."
        )
    elif status == "insufficient_data":
        message = (
            f"{exercise}: there is not enough reliable, comparable history to identify "
            "a possible plateau."
        )
    elif status == "not_measurable":
        message = (
            f"{exercise}: the stored workout measures cannot assess a plateau for your "
            "flexibility goal."
        )
    else:
        message = (
            f"{exercise}: comparable recorded measures are changing or mixed, so it is "
            "not flagged as a plateau."
        )

    if goal == "Strength":
        message += " Load, sets, and reps are considered together; load alone is not enough."
    elif goal == "Muscle building":
        message += " For your muscle-building goal, these records do not establish muscle gain."
    elif goal == "Endurance":
        message += " This check focuses on sets and reps and does not measure endurance capacity."
    elif goal == "General fitness":
        message += " This is a workout-record summary, not an overall fitness rating."
    if experience in ("Beginner", "Intermediate", "Advanced"):
        message += f" Your profile lists {experience.lower()} experience."
    return message


def detect_stalled_progress(performance_trends: list[dict], profile: dict | None) -> dict:
    """Identify cautious possible plateaus from existing exercise trend metrics."""
    member_profile = profile if isinstance(profile, dict) else {}
    goal = member_profile.get("primary_goal")
    experience = member_profile.get("experience_level")
    if goal == "Flexibility":
        required_metrics = ()
    elif goal == "Endurance":
        required_metrics = ("sets", "reps")
    else:
        required_metrics = ("weight_kg", "sets", "reps")

    items = []
    for trend in performance_trends if isinstance(performance_trends, list) else []:
        if not isinstance(trend, dict):
            continue
        exercise = trend.get("exercise", "Exercise")
        comparisons = trend.get("metric_comparisons")
        comparisons = comparisons if isinstance(comparisons, dict) else {}
        if goal == "Flexibility":
            status = "not_measurable"
        elif trend.get("session_count", 0) < 6 or any(
            comparisons.get(metric) is None for metric in required_metrics
        ):
            status = "insufficient_data"
        elif any(
            comparisons[metric].get("consistent_spread") is not True
            for metric in required_metrics
        ):
            status = "insufficient_data"
        elif all(
            comparisons[metric].get("direction") == "stable"
            for metric in required_metrics
        ):
            status = "possible_plateau"
        else:
            status = "not_stalled"

        evidence = []
        for metric, label, unit in (
            ("weight_kg", "load", " kg"),
            ("sets", "sets", ""),
            ("reps", "reps per set", ""),
        ):
            comparison = comparisons.get(metric)
            if comparison is not None and metric in required_metrics:
                evidence.append(
                    f"{label} median {comparison['earlier_median']:g}{unit} to "
                    f"{comparison['recent_median']:g}{unit}"
                )
        items.append(
            {
                "exercise": exercise,
                "status": status,
                "session_count": trend.get("session_count", 0),
                "evidence": evidence,
                "explanation": _plateau_explanation(
                    status,
                    exercise,
                    trend.get("session_count", 0),
                    evidence,
                    goal,
                    experience,
                ),
            }
        )

    plateaus = [item["exercise"] for item in items if item["status"] == "possible_plateau"]
    if plateaus:
        summary = "Possible plateau detected in: " + ", ".join(plateaus) + "."
    elif not items:
        summary = "No dated exercise sessions are available for plateau checks yet."
    elif all(item["status"] in ("insufficient_data", "not_measurable") for item in items):
        summary = "There is not enough comparable data to assess a possible plateau yet."
    else:
        summary = "No possible plateau was detected in the comparable recorded sessions."
    return {"summary": summary, "items": items, "exercises": plateaus}

from datetime import date, datetime


RECENT_ACTIVITY_MAX_DAYS = 7
MODERATE_GAP_MAX_DAYS = 21


def _parse_workout_date(value: object) -> date | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
    except ValueError:
        return None


def get_inactivity_status(
    workout_history: list[dict],
    profile: dict | None,
    today: date | None = None,
    recent_activity_max_days: int = RECENT_ACTIVITY_MAX_DAYS,
    moderate_gap_max_days: int = MODERATE_GAP_MAX_DAYS,
) -> dict:
    """Describe the gap since the latest valid logged workout date."""
    if (
        type(recent_activity_max_days) is not int
        or recent_activity_max_days < 0
        or type(moderate_gap_max_days) is not int
        or moderate_gap_max_days <= recent_activity_max_days
    ):
        raise ValueError("Inactivity thresholds must be ordered non-negative integers")

    current_date = (
        today.date() if isinstance(today, datetime)
        else today if type(today) is date
        else date.today()
    )
    records = workout_history if isinstance(workout_history, list) else []
    valid_dates = []
    history_has_records = bool(records)
    for record in records:
        if isinstance(record, dict):
            logged = _parse_workout_date(record.get("logged_at"))
            if logged is not None and logged <= current_date:
                valid_dates.append(logged)

    if not history_has_records:
        status = "no_history"
        last_date = None
        days_elapsed = None
        message = "There is no recorded workout history yet, so an activity gap cannot be calculated."
    elif not valid_dates:
        status = "unavailable"
        last_date = None
        days_elapsed = None
        message = (
            "There is no valid past workout date in the available log, so an activity gap "
            "cannot be calculated. Missing logs do not show whether you exercised."
        )
    else:
        last_date = max(valid_dates)
        days_elapsed = (current_date - last_date).days
        if days_elapsed <= recent_activity_max_days:
            status = "recent_activity"
            message = "Your log shows recent recorded activity."
        elif days_elapsed <= moderate_gap_max_days:
            status = "moderate_gap"
            message = (
                "There is a moderate gap in recorded activity. The log may not include "
                "every workout, so this is only a record-based check-in."
            )
        else:
            status = "extended_gap"
            message = (
                "There is an extended gap in recorded activity. This does not establish "
                "that you stopped exercising; it only describes the dates in your log."
            )

    member_profile = profile if isinstance(profile, dict) else {}
    target = member_profile.get("target_workout_days_per_week")
    if type(target) is int and 1 <= target <= 7 and status not in ("no_history", "unavailable"):
        day_label = "day" if target == 1 else "days"
        message += f" Your profile target is {target} workout {day_label} per week."
    goal = member_profile.get("primary_goal")
    if isinstance(goal, str) and goal.strip() and status not in ("no_history", "unavailable"):
        message += f" This status does not measure progress toward your {goal.lower()} goal."

    return {
        "status": status,
        "last_recorded_date": last_date.isoformat() if last_date is not None else None,
        "days_since_last_workout": days_elapsed,
        "message": message,
        "recent_activity_max_days": recent_activity_max_days,
        "moderate_gap_max_days": moderate_gap_max_days,
    }
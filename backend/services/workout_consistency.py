from datetime import date, datetime, timedelta


def _workout_date(value: object) -> date | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
    except ValueError:
        return None


def _valid_target(target: object) -> bool:
    return type(target) is int and 1 <= target <= 7


def _activity_pattern(completed_weeks: list[dict]) -> str:
    active_counts = [week["workout_days"] for week in completed_weeks if week["workout_days"] > 0]
    if len(active_counts) < 3:
        return "insufficient_history"

    recent = [week["workout_days"] for week in completed_weeks[-3:]]
    if len(recent) == 3 and recent[0] <= recent[1] <= recent[2] and recent[0] < recent[2]:
        return "improving"
    if len(recent) == 3 and recent[0] >= recent[1] >= recent[2] and recent[0] > recent[2]:
        return "declining"
    if len(set(recent)) == 1 and recent[0] > 0:
        return "consistent"
    return "irregular"


def track_workout_consistency(
    workout_history: list[dict], target_days_per_week: int | None, today: date | None = None
) -> dict:
    """Summarize distinct logged workout days over eight calendar weeks."""
    current_date = today if isinstance(today, date) else date.today()
    current_week_start = current_date - timedelta(days=current_date.weekday())
    target = target_days_per_week if _valid_target(target_days_per_week) else None

    recorded_dates = set()
    undated_record_count = 0
    if isinstance(workout_history, list):
        for record in workout_history:
            if isinstance(record, dict):
                logged = _workout_date(record.get("logged_at"))
                if logged is None:
                    undated_record_count += 1
                elif logged <= current_date:
                    recorded_dates.add(logged)

    weeks = []
    for weeks_ago in range(7, -1, -1):
        week_start = current_week_start - timedelta(weeks=weeks_ago)
        week_end = week_start + timedelta(days=6)
        is_current = weeks_ago == 0
        workout_days = sum(
            1 for logged in recorded_dates
            if week_start <= logged <= min(week_end, current_date)
        )
        if is_current:
            status = "in_progress" if target is not None else "target_not_set"
        elif target is None:
            status = "target_not_set"
        else:
            status = "met_target" if workout_days >= target else "below_target"
        weeks.append(
            {
                "week_start": week_start.isoformat(),
                "week_end": week_end.isoformat(),
                "workout_days": workout_days,
                "target_days": target,
                "is_current_week": is_current,
                "status": status,
            }
        )

    completed = weeks[:-1]
    active_completed = sum(week["workout_days"] > 0 for week in completed)
    valid_dates_in_view = [
        logged for logged in recorded_dates
        if weeks[0]["week_start"] <= logged.isoformat() <= current_date.isoformat()
    ]
    pattern = _activity_pattern(completed)

    if not valid_dates_in_view:
        summary = (
            "No valid workout dates are recorded in this eight-week view. "
            "This cannot show whether you exercised without logging it."
        )
    elif target is None:
        summary = (
            "No weekly target is set, so these eight weeks show recorded workout days "
            "without a target comparison. Missing logs do not establish that no workout happened."
        )
    else:
        met_weeks = sum(week["status"] == "met_target" for week in completed)
        current_count = weeks[-1]["workout_days"]
        summary = (
            f"Across seven completed weeks, recorded workout days met your target of "
            f"{target} per week in {met_weeks} weeks. The current week has "
            f"{current_count} logged workout days so far and is still in progress. "
            "Missing logs do not establish that no workout happened."
        )

    return {
        "weeks": weeks,
        "target_days_per_week": target,
        "pattern": pattern,
        "summary": summary,
        "completed_weeks_with_logs": active_completed,
        "undated_records": undated_record_count,
    }
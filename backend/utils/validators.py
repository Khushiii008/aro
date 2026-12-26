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
            if not isinstance(value, str) or not value.strip():
                errors[field] = "must be a non-empty string"
        elif field in ("sets", "reps"):
            if type(value) is not int or value <= 0:
                errors[field] = "must be a positive integer"
        elif isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
            errors[field] = "must be a non-negative number"

    return {
        "is_valid": not errors,
        "is_complete": not missing_fields,
        "missing_fields": missing_fields,
        "errors": errors,
    }
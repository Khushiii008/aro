import hashlib
import hmac
import json
import secrets
import sqlite3
from contextlib import closing

from backend.database.db import get_connection
from backend.utils.exercises import normalize_exercise_name
from backend.utils.validators import validate_fitness_profile, validate_workout_data


_PBKDF2_ITERATIONS = 600_000
_SALT_BYTES = 16
_HASH_NAME = "sha256"
_HASH_FORMAT = "pbkdf2_sha256"


def _hash_password(password: str) -> str:
    """Return a salted, self-describing PBKDF2 password hash."""
    salt = secrets.token_bytes(_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(
        _HASH_NAME,
        password.encode("utf-8"),
        salt,
        _PBKDF2_ITERATIONS,
    )
    return f"{_HASH_FORMAT}${_PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def register_user(username: str, password: str, role: str) -> int | None:
    """Create a user and return its ID, or None if the username is taken.

    Empty username or password values and unsupported roles raise ValueError.
    """
    if not isinstance(username, str) or not username.strip():
        raise ValueError("Username must not be empty")
    if not isinstance(password, str) or not password:
        raise ValueError("Password must not be empty")
    if not isinstance(role, str) or role not in ("member", "trainer"):
        raise ValueError("Role must be 'member' or 'trainer'")

    normalized_username = username.strip()
    password_hash = _hash_password(password)

    with closing(get_connection()) as connection:
        try:
            cursor = connection.execute(
                "INSERT OR IGNORE INTO users (username, password_hash, role) "
                "VALUES (?, ?, ?)",
                (normalized_username, password_hash, role),
            )
            connection.commit()
        except sqlite3.Error:
            connection.rollback()
            raise

        if cursor.rowcount == 0:
            return None
        return cursor.lastrowid


def authenticate_user(username: str, password: str) -> dict | None:
    """Return a user's ID, username, and role, or None for invalid credentials.

    Empty username or password values raise ValueError.
    """
    if not isinstance(username, str) or not username.strip():
        raise ValueError("Username must not be empty")
    if not isinstance(password, str) or not password:
        raise ValueError("Password must not be empty")

    with closing(get_connection()) as connection:
        row = connection.execute(
            "SELECT id, username, password_hash, role FROM users WHERE username = ?",
            (username.strip(),),
        ).fetchone()

    if row is None:
        return None

    user_id, stored_username, stored_hash, role = row
    try:
        algorithm, iterations_text, salt_hex, digest_hex = stored_hash.split("$", 3)
        iterations = int(iterations_text)
        salt = bytes.fromhex(salt_hex)
        expected_digest = bytes.fromhex(digest_hex)
        if algorithm != _HASH_FORMAT or iterations < _PBKDF2_ITERATIONS:
            return None
    except (AttributeError, ValueError):
        return None

    actual_digest = hashlib.pbkdf2_hmac(
        _HASH_NAME,
        password.encode("utf-8"),
        salt,
        iterations,
    )
    if not hmac.compare_digest(actual_digest, expected_digest):
        return None

    return {"id": user_id, "username": stored_username, "role": role}

def save_workout(member_id: int, workout_data: dict) -> int:
    """Validate and save a workout for member_id; return its new ID."""
    if not isinstance(workout_data, dict):
        raise ValueError("Workout data must be a dictionary")

    validation = validate_workout_data(workout_data)
    if not validation["is_valid"] or not validation["is_complete"]:
        details = []
        if validation["missing_fields"]:
            details.append("missing: " + ", ".join(validation["missing_fields"]))
        if validation["errors"]:
            details.append(
                "invalid: "
                + ", ".join(
                    f"{field} {message}"
                    for field, message in validation["errors"].items()
                )
            )
        raise ValueError(
            "Workout data is invalid or incomplete (" + "; ".join(details) + ")"
        )

    with closing(get_connection()) as connection:
        try:
            cursor = connection.execute(
                "INSERT INTO workouts "
                "(member_id, exercise, sets, reps, weight_kg) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    member_id,
                    normalize_exercise_name(workout_data["exercise"]),
                    workout_data["sets"],
                    workout_data["reps"],
                    workout_data["weight_kg"],
                ),
            )
            connection.commit()
        except sqlite3.IntegrityError as exc:
            connection.rollback()
            raise ValueError("Workout could not be saved for this member") from exc
        except sqlite3.Error:
            connection.rollback()
            raise

        return cursor.lastrowid


def get_workout_history(member_id: int) -> list[dict]:
    """Return a member's workouts, newest inserted record first."""
    with closing(get_connection()) as connection:
        cursor = connection.execute(
            "SELECT id, member_id, exercise, sets, reps, weight_kg, logged_at "
            "FROM workouts WHERE member_id = ? ORDER BY id DESC",
            (member_id,),
        )
        columns = [description[0] for description in cursor.description]
        records = [dict(zip(columns, row)) for row in cursor.fetchall()]

    for record in records:
        record["exercise"] = normalize_exercise_name(record.get("exercise"))
    return records


def undo_last_workout(member_id: int) -> bool:
    """Delete this member's most recently inserted workout, if one exists."""
    with closing(get_connection()) as connection:
        cursor = connection.execute(
            "DELETE FROM workouts "
            "WHERE member_id = ? AND id = ("
            "SELECT id FROM workouts WHERE member_id = ? ORDER BY id DESC LIMIT 1"
            ")",
            (member_id, member_id),
        )
        connection.commit()
        return cursor.rowcount > 0

def get_member_profile(member_id: int) -> dict | None:
    """Return one member's fitness profile, or None when it is not set up."""
    with closing(get_connection()) as connection:
        row = connection.execute(
            "SELECT primary_goal, experience_level, target_workout_days_per_week, "
            "preferred_workout_duration_minutes, available_equipment "
            "FROM member_profiles WHERE member_id = ?",
            (member_id,),
        ).fetchone()

    if row is None:
        return None

    try:
        equipment = json.loads(row[4])
    except (TypeError, ValueError):
        equipment = []
    if not isinstance(equipment, list):
        equipment = []

    return {
        "primary_goal": row[0],
        "experience_level": row[1],
        "target_workout_days_per_week": row[2],
        "preferred_workout_duration_minutes": row[3],
        "available_equipment": equipment,
    }


def save_member_profile(member_id: int, profile: dict) -> dict:
    """Create or update a member's profile and return its normalized values."""
    validation = validate_fitness_profile(profile)
    if not validation["is_valid"]:
        details = "; ".join(
            f"{field}: {message}" for field, message in validation["errors"].items()
        )
        raise ValueError("Fitness profile is invalid (" + details + ")")

    normalized = {
        "primary_goal": profile.get("primary_goal") or None,
        "experience_level": profile.get("experience_level") or None,
        "target_workout_days_per_week": profile.get("target_workout_days_per_week"),
        "preferred_workout_duration_minutes": profile.get(
            "preferred_workout_duration_minutes"
        ),
        "available_equipment": profile.get("available_equipment") or [],
    }
    with closing(get_connection()) as connection:
        try:
            connection.execute(
                "INSERT INTO member_profiles (member_id, primary_goal, experience_level, "
                "target_workout_days_per_week, preferred_workout_duration_minutes, "
                "available_equipment) VALUES (?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(member_id) DO UPDATE SET "
                "primary_goal = excluded.primary_goal, "
                "experience_level = excluded.experience_level, "
                "target_workout_days_per_week = excluded.target_workout_days_per_week, "
                "preferred_workout_duration_minutes = "
                "excluded.preferred_workout_duration_minutes, "
                "available_equipment = excluded.available_equipment",
                (
                    member_id,
                    normalized["primary_goal"],
                    normalized["experience_level"],
                    normalized["target_workout_days_per_week"],
                    normalized["preferred_workout_duration_minutes"],
                    json.dumps(normalized["available_equipment"]),
                ),
            )
            connection.commit()
        except sqlite3.IntegrityError as exc:
            connection.rollback()
            raise ValueError("Fitness profile could not be saved for this member") from exc
        except sqlite3.Error:
            connection.rollback()
            raise

    return normalized

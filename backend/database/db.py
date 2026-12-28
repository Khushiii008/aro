import sqlite3
from pathlib import Path


DATABASE_PATH = Path(__file__).resolve().parents[2] / "aro.db"


def get_connection() -> sqlite3.Connection:
    """Open the project database with foreign-key enforcement enabled."""
    connection = sqlite3.connect(DATABASE_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database() -> None:
    """Create the application tables if they do not already exist."""
    connection = get_connection()
    try:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('member', 'trainer')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS trainer_assignments (
                id INTEGER PRIMARY KEY,
                trainer_id INTEGER NOT NULL,
                member_id INTEGER NOT NULL,
                UNIQUE (trainer_id, member_id),
                CHECK (trainer_id != member_id),
                FOREIGN KEY (trainer_id) REFERENCES users (id),
                FOREIGN KEY (member_id) REFERENCES users (id)
            );

            CREATE TABLE IF NOT EXISTS workouts (
                id INTEGER PRIMARY KEY,
                member_id INTEGER NOT NULL,
                exercise TEXT NOT NULL,
                sets INTEGER NOT NULL CHECK (sets > 0),
                reps INTEGER NOT NULL CHECK (reps > 0),
                weight_kg REAL NOT NULL CHECK (weight_kg >= 0),
                logged_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (member_id) REFERENCES users (id)
            );
            CREATE TABLE IF NOT EXISTS member_profiles (
                member_id INTEGER PRIMARY KEY,
                primary_goal TEXT CHECK (
                    primary_goal IS NULL OR primary_goal IN (
                        'Strength', 'Muscle building', 'Endurance',
                        'General fitness', 'Flexibility'
                    )
                ),
                experience_level TEXT CHECK (
                    experience_level IS NULL OR experience_level IN (
                        'Beginner', 'Intermediate', 'Advanced'
                    )
                ),
                target_workout_days_per_week INTEGER CHECK (
                    target_workout_days_per_week IS NULL OR
                    target_workout_days_per_week BETWEEN 1 AND 7
                ),
                preferred_workout_duration_minutes INTEGER CHECK (
                    preferred_workout_duration_minutes IS NULL OR
                    preferred_workout_duration_minutes > 0
                ),
                available_equipment TEXT NOT NULL DEFAULT '[]',
                FOREIGN KEY (member_id) REFERENCES users (id) ON DELETE CASCADE
            );
            """
        )
    finally:
        connection.close()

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
            """
        )
    finally:
        connection.close()

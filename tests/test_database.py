import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.database import db


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "test_aro.db"
        self.database_path_patch = patch.object(db, "DATABASE_PATH", self.database_path)
        self.database_path_patch.start()

    def tearDown(self):
        self.database_path_patch.stop()
        self.temp_dir.cleanup()

    def test_initialize_database_creates_expected_tables(self):
        db.initialize_database()

        connection = sqlite3.connect(self.database_path)
        try:
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = ?",
                    ("table",),
                )
            }
        finally:
            connection.close()

        self.assertTrue({"users", "trainer_assignments", "workouts"} <= tables)

    def test_initialize_database_is_idempotent_and_preserves_data(self):
        db.initialize_database()
        connection = db.get_connection()
        try:
            connection.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                ("member_one", "test_hash", "member"),
            )
            connection.commit()
        finally:
            connection.close()

        db.initialize_database()

        connection = db.get_connection()
        try:
            user = connection.execute(
                "SELECT username, role FROM users WHERE username = ?",
                ("member_one",),
            ).fetchone()
        finally:
            connection.close()

        self.assertEqual(user, ("member_one", "member"))

    def test_get_connection_enables_foreign_keys(self):
        connection = db.get_connection()
        try:
            foreign_keys_enabled = connection.execute(
                "PRAGMA foreign_keys"
            ).fetchone()[0]
        finally:
            connection.close()

        self.assertEqual(foreign_keys_enabled, 1)


if __name__ == "__main__":
    unittest.main()

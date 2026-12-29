import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.database import db
from backend.database import operations


class WorkoutOperationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "test_workouts.db"
        self.database_path_patch = patch.object(db, "DATABASE_PATH", self.database_path)
        self.database_path_patch.start()
        db.initialize_database()
        self.member_one_id = self._create_member("member_one")
        self.member_two_id = self._create_member("member_two")

    def tearDown(self):
        self.database_path_patch.stop()
        self.temp_dir.cleanup()

    def _create_member(self, username):
        connection = db.get_connection()
        try:
            cursor = connection.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                (username, "test_hash", "member"),
            )
            connection.commit()
            return cursor.lastrowid
        finally:
            connection.close()

    @staticmethod
    def _workout(exercise="Squat", sets=3, reps=8, weight_kg=40.0):
        return {
            "exercise": exercise,
            "sets": sets,
            "reps": reps,
            "weight_kg": weight_kg,
        }

    def test_save_valid_workout_returns_new_id(self):
        workout_id = operations.save_workout(
            self.member_one_id,
            self._workout(),
        )

        self.assertIsInstance(workout_id, int)
        history = operations.get_workout_history(self.member_one_id)
        self.assertEqual([record["id"] for record in history], [workout_id])
        self.assertEqual(history[0]["exercise"], "Squat")

    def test_save_normalizes_new_name_and_read_normalizes_legacy_without_updating_it(self):
        workout_id = operations.save_workout(
            self.member_one_id, self._workout(exercise="  PUSH---UPS  ")
        )
        connection = db.get_connection()
        try:
            connection.execute(
                "INSERT INTO workouts (member_id, exercise, sets, reps, weight_kg) "
                "VALUES (?, ?, ?, ?, ?)",
                (self.member_one_id, "push-up", 3, 8, 20.0),
            )
            connection.commit()
            stored = connection.execute(
                "SELECT exercise FROM workouts WHERE id = ?", (workout_id,)
            ).fetchone()[0]
        finally:
            connection.close()

        history = operations.get_workout_history(self.member_one_id)

        self.assertEqual(stored, "Push Up")
        self.assertEqual([record["exercise"] for record in history], ["Push Up", "Push Up"])
        connection = db.get_connection()
        try:
            legacy_stored = connection.execute(
                "SELECT exercise FROM workouts WHERE exercise = 'push-up'"
            ).fetchone()[0]
        finally:
            connection.close()
        self.assertEqual(legacy_stored, "push-up")

    def test_save_rejects_incomplete_workout(self):
        incomplete_workout = {"exercise": "Squat", "sets": 3, "reps": 8}

        with self.assertRaisesRegex(ValueError, "missing: weight_kg"):
            operations.save_workout(self.member_one_id, incomplete_workout)

    def test_save_rejects_invalid_workout_values(self):
        invalid_workouts = (
            self._workout(exercise="---"),
            self._workout(sets=0),
            self._workout(reps="eight"),
            self._workout(weight_kg=-1),
            self._workout(weight_kg=float("nan")),
            self._workout(weight_kg=float("inf")),
            self._workout(weight_kg=float("-inf")),
        )

        for workout in invalid_workouts:
            with self.subTest(workout=workout):
                with self.assertRaises(ValueError):
                    operations.save_workout(self.member_one_id, workout)

    def test_history_returns_only_requested_members_records(self):
        own_id = operations.save_workout(self.member_one_id, self._workout())
        other_id = operations.save_workout(
            self.member_two_id,
            self._workout(exercise="Bench press"),
        )

        history = operations.get_workout_history(self.member_one_id)

        self.assertEqual([record["id"] for record in history], [own_id])
        self.assertNotIn(other_id, [record["id"] for record in history])
        self.assertTrue(all(record["member_id"] == self.member_one_id for record in history))

    def test_history_is_ordered_newest_first(self):
        older_id = operations.save_workout(
            self.member_one_id,
            self._workout(exercise="Squat"),
        )
        newer_id = operations.save_workout(
            self.member_one_id,
            self._workout(exercise="Deadlift"),
        )

        history = operations.get_workout_history(self.member_one_id)

        self.assertEqual([record["id"] for record in history], [newer_id, older_id])

    def test_undo_deletes_only_requested_members_latest_workout(self):
        older_id = operations.save_workout(
            self.member_one_id,
            self._workout(exercise="Squat"),
        )
        latest_id = operations.save_workout(
            self.member_one_id,
            self._workout(exercise="Deadlift"),
        )
        other_id = operations.save_workout(
            self.member_two_id,
            self._workout(exercise="Bench press"),
        )

        self.assertTrue(operations.undo_last_workout(self.member_one_id))

        own_history = operations.get_workout_history(self.member_one_id)
        other_history = operations.get_workout_history(self.member_two_id)
        self.assertEqual([record["id"] for record in own_history], [older_id])
        self.assertNotIn(latest_id, [record["id"] for record in own_history])
        self.assertEqual([record["id"] for record in other_history], [other_id])

    def test_undo_does_not_affect_another_members_workout(self):
        operations.save_workout(self.member_one_id, self._workout())
        other_id = operations.save_workout(
            self.member_two_id,
            self._workout(exercise="Bench press"),
        )

        operations.undo_last_workout(self.member_one_id)

        other_history = operations.get_workout_history(self.member_two_id)
        self.assertEqual([record["id"] for record in other_history], [other_id])

    def test_undo_returns_false_when_member_has_no_workouts(self):
        self.assertFalse(operations.undo_last_workout(self.member_one_id))


if __name__ == "__main__":
    unittest.main()

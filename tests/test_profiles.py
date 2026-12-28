import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.database import db, operations
from backend.routes import profile as profile_route
from backend.routes import progress as progress_route
from backend.routes import workout as workout_route
from backend.utils.validators import validate_fitness_profile


class FitnessProfileTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "test_profiles.db"
        self.database_path_patch = patch.object(db, "DATABASE_PATH", self.database_path)
        self.database_path_patch.start()
        db.initialize_database()
        self.member_one = self._create_user("member_one", "member")
        self.member_two = self._create_user("member_two", "member")
        self.trainer = self._create_user("trainer_one", "trainer")

    def tearDown(self):
        self.database_path_patch.stop()
        self.temp_dir.cleanup()

    @staticmethod
    def _create_user(username, role):
        connection = db.get_connection()
        try:
            cursor = connection.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                (username, "test_hash", role),
            )
            connection.commit()
            return {"id": cursor.lastrowid, "username": username, "role": role}
        finally:
            connection.close()

    @staticmethod
    def _profile(**changes):
        profile = {
            "primary_goal": "Strength",
            "experience_level": "Beginner",
            "target_workout_days_per_week": 3,
            "preferred_workout_duration_minutes": 45,
            "available_equipment": ["Gym", "Bodyweight"],
        }
        profile.update(changes)
        return profile

    def test_member_can_create_and_retrieve_profile(self):
        saved = profile_route.update_fitness_profile(
            self.member_one, self._profile()
        )

        self.assertEqual(saved, self._profile())
        self.assertEqual(
            profile_route.get_fitness_profile(self.member_one),
            self._profile(),
        )

    def test_member_can_update_existing_profile(self):
        profile_route.update_fitness_profile(self.member_one, self._profile())
        updated = self._profile(
            primary_goal="Endurance",
            experience_level="Intermediate",
            target_workout_days_per_week=5,
            preferred_workout_duration_minutes=30,
            available_equipment=["Home equipment"],
        )

        self.assertEqual(
            profile_route.update_fitness_profile(self.member_one, updated), updated
        )
        self.assertEqual(profile_route.get_fitness_profile(self.member_one), updated)

    def test_profile_fields_are_optional(self):
        empty_profile = {
            "primary_goal": None,
            "experience_level": None,
            "target_workout_days_per_week": None,
            "preferred_workout_duration_minutes": None,
            "available_equipment": [],
        }

        self.assertEqual(
            profile_route.update_fitness_profile(self.member_one, empty_profile),
            empty_profile,
        )
        self.assertEqual(profile_route.get_fitness_profile(self.member_one), empty_profile)

    def test_profile_validation_rejects_invalid_values(self):
        invalid_profiles = (
            self._profile(primary_goal="Powerlifting"),
            self._profile(experience_level="Expert"),
            self._profile(target_workout_days_per_week=0),
            self._profile(target_workout_days_per_week=8),
            self._profile(target_workout_days_per_week=True),
            self._profile(preferred_workout_duration_minutes=0),
            self._profile(preferred_workout_duration_minutes=45.5),
            self._profile(available_equipment=["Treadmill"]),
            self._profile(available_equipment=["Gym", "Gym"]),
        )

        for profile in invalid_profiles:
            with self.subTest(profile=profile):
                self.assertFalse(validate_fitness_profile(profile)["is_valid"])
                with self.assertRaises(ValueError):
                    profile_route.update_fitness_profile(self.member_one, profile)

    def test_profiles_are_isolated_between_members(self):
        first_profile = self._profile(primary_goal="Strength")
        second_profile = self._profile(primary_goal="Flexibility")
        profile_route.update_fitness_profile(self.member_one, first_profile)
        profile_route.update_fitness_profile(self.member_two, second_profile)

        self.assertEqual(profile_route.get_fitness_profile(self.member_one), first_profile)
        self.assertEqual(profile_route.get_fitness_profile(self.member_two), second_profile)
        profile_route.update_fitness_profile(
            self.member_one, self._profile(primary_goal="Endurance")
        )
        self.assertEqual(profile_route.get_fitness_profile(self.member_two), second_profile)

    def test_trainers_cannot_read_or_update_member_profiles(self):
        with self.assertRaises(PermissionError):
            profile_route.get_fitness_profile(self.trainer)
        with self.assertRaises(PermissionError):
            profile_route.update_fitness_profile(self.trainer, self._profile())

    def test_profile_update_is_reflected_in_coaching_and_progress_insights(self):
        from datetime import date

        workout = {
            "exercise": "Squat",
            "sets": 3,
            "reps": 8,
            "weight_kg": 40,
        }
        operations.save_workout(self.member_one["id"], workout)
        profile_route.update_fitness_profile(
            self.member_one,
            self._profile(primary_goal="Strength", target_workout_days_per_week=1),
        )
        first_coaching = workout_route.get_workout_coaching(
            self.member_one, workout, {"requires_safety_review": False}
        )
        first_progress = progress_route.get_member_progress(self.member_one)

        profile_route.update_fitness_profile(
            self.member_one,
            self._profile(
                primary_goal="Endurance",
                experience_level="Advanced",
                target_workout_days_per_week=4,
            ),
        )
        updated_coaching = workout_route.get_workout_coaching(
            self.member_one, workout, {"requires_safety_review": False}
        )
        updated_progress = progress_route.get_member_progress(self.member_one)

        self.assertEqual(first_coaching["decision"], updated_coaching["decision"])
        self.assertIn("strength goal", first_coaching["explanation"])
        self.assertIn("endurance", updated_coaching["explanation"].lower())
        self.assertIn("Strength context", first_progress["insights"]["goal_context"])
        self.assertIn("Endurance context", updated_progress["insights"]["goal_context"])
        self.assertEqual(first_progress["insights"]["weekly_consistency"]["target_days_per_week"], 1)
        self.assertEqual(updated_progress["insights"]["weekly_consistency"]["target_days_per_week"], 4)
        self.assertEqual(updated_progress["history"][0]["exercise"], "Squat")

    def test_missing_profile_keeps_coaching_and_progress_available(self):
        workout = {
            "exercise": "Squat",
            "sets": 3,
            "reps": 8,
            "weight_kg": 40,
        }

        coaching = workout_route.get_workout_coaching(
            self.member_one,
            workout,
            {"requires_safety_review": False},
        )
        progress = progress_route.get_member_progress(self.member_one)

        self.assertEqual(coaching["decision"]["decision"], "more_data_needed")
        self.assertIn("set a primary goal", progress["insights"]["goal_context"])
        self.assertIn("No valid workout dates", progress["insights"]["consistency"])
        self.assertEqual(progress["history"], [])
    def test_missing_profile_returns_none(self):
        self.assertIsNone(profile_route.get_fitness_profile(self.member_one))


if __name__ == "__main__":
    unittest.main()
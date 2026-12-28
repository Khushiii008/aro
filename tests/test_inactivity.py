from datetime import date, timedelta
import unittest
from unittest.mock import patch

from backend.routes import progress as progress_route
from backend.routes import workout as workout_route
from backend.services.inactivity import get_inactivity_status


class InactivityTests(unittest.TestCase):
    TODAY = date(2026, 12, 28)

    @staticmethod
    def _history(logged_at):
        return [{"exercise": "Squat", "logged_at": logged_at}]

    def test_recent_activity(self):
        result = get_inactivity_status(
            self._history("2026-12-25 10:00:00"), None, self.TODAY
        )

        self.assertEqual(result["status"], "recent_activity")
        self.assertEqual(result["days_since_last_workout"], 3)
        self.assertEqual(result["last_recorded_date"], "2026-12-25")

    def test_default_threshold_boundaries(self):
        cases = (
            (7, "recent_activity"),
            (8, "moderate_gap"),
            (21, "moderate_gap"),
            (22, "extended_gap"),
        )
        for elapsed, expected in cases:
            with self.subTest(elapsed=elapsed):
                result = get_inactivity_status(
                    self._history((self.TODAY - timedelta(days=elapsed)).isoformat()),
                    None,
                    self.TODAY,
                )
                self.assertEqual(result["status"], expected)
    def test_moderate_gap(self):
        result = get_inactivity_status(
            self._history("2026-12-18 10:00:00"), None, self.TODAY
        )

        self.assertEqual(result["status"], "moderate_gap")
        self.assertEqual(result["days_since_last_workout"], 10)
        self.assertIn("may not include every workout", result["message"])

    def test_extended_gap_is_non_judgmental(self):
        result = get_inactivity_status(
            self._history("2026-11-28 10:00:00"), None, self.TODAY
        )

        self.assertEqual(result["status"], "extended_gap")
        self.assertEqual(result["days_since_last_workout"], 30)
        self.assertIn("does not establish that you stopped exercising", result["message"])
        self.assertNotIn("should exercise", result["message"])

    def test_member_with_no_history_is_not_inactive(self):
        result = get_inactivity_status([], None, self.TODAY)

        self.assertEqual(result["status"], "no_history")
        self.assertIsNone(result["days_since_last_workout"])
        self.assertIsNone(result["last_recorded_date"])

    def test_missing_and_invalid_dates_are_unavailable_not_inactive(self):
        for history in (
            [{"logged_at": None}],
            [{"logged_at": "not-a-date"}],
            [{"logged_at": ""}],
        ):
            with self.subTest(history=history):
                result = get_inactivity_status(history, None, self.TODAY)
                self.assertEqual(result["status"], "unavailable")
                self.assertIsNone(result["days_since_last_workout"])

    def test_future_dates_are_ignored(self):
        result = get_inactivity_status(
            self._history("2027-01-02 10:00:00"), None, self.TODAY
        )

        self.assertEqual(result["status"], "unavailable")
        self.assertIsNone(result["last_recorded_date"])

    def test_latest_valid_past_date_is_used_when_future_record_exists(self):
        result = get_inactivity_status(
            [
                {"logged_at": "2027-01-02 10:00:00"},
                {"logged_at": "2026-12-20 10:00:00"},
            ],
            None,
            self.TODAY,
        )

        self.assertEqual(result["last_recorded_date"], "2026-12-20")
        self.assertEqual(result["days_since_last_workout"], 8)

    def test_profiles_personalize_goal_and_target_without_changing_status(self):
        history = self._history("2026-12-18 10:00:00")
        one_day = get_inactivity_status(
            history, {"primary_goal": "Strength", "target_workout_days_per_week": 1}, self.TODAY
        )
        five_days = get_inactivity_status(
            history, {"primary_goal": "Endurance", "target_workout_days_per_week": 5}, self.TODAY
        )
        no_profile = get_inactivity_status(history, None, self.TODAY)

        self.assertEqual(one_day["status"], five_days["status"])
        self.assertIn("1 workout day per week", one_day["message"])
        self.assertIn("5 workout days per week", five_days["message"])
        self.assertIn("strength goal", one_day["message"])
        self.assertNotIn("profile target", no_profile["message"])

    def test_member_progress_inactivity_uses_only_authenticated_history(self):
        first = {"id": 61, "username": "first", "role": "member"}
        second = {"id": 62, "username": "second", "role": "member"}
        histories = {
            61: self._history("2026-12-25 10:00:00"),
            62: self._history("2026-11-28 10:00:00"),
        }
        with (
            patch.object(
                progress_route,
                "get_member_workout_history",
                side_effect=lambda user: histories[user["id"]],
            ) as get_history,
            patch.object(progress_route, "get_fitness_profile", return_value=None),
        ):
            first_result = progress_route.get_member_progress(first)
            second_result = progress_route.get_member_progress(second)

        self.assertEqual(first_result["insights"]["inactivity"]["status"], "recent_activity")
        self.assertEqual(second_result["insights"]["inactivity"]["status"], "extended_gap")
        self.assertEqual(get_history.call_args_list[0].args[0], first)
        self.assertEqual(get_history.call_args_list[1].args[0], second)

    def test_pain_safety_pause_remains_authoritative(self):
        member = {"id": 63, "username": "member", "role": "member"}
        with (
            patch.object(workout_route, "get_workout_history", return_value=[]),
            patch.object(workout_route, "get_fitness_profile", return_value=None),
        ):
            result = workout_route.get_workout_coaching(
                member,
                {"exercise": "Squat", "sets": 3, "reps": 8, "weight_kg": 40},
                {"requires_safety_review": True},
            )

        self.assertEqual(result["decision"]["decision"], "pause_progression")
        self.assertIn("paused for safety review", result["explanation"].lower())

    def test_thresholds_are_configurable(self):
        result = get_inactivity_status(
            self._history("2026-12-18 10:00:00"),
            None,
            self.TODAY,
            recent_activity_max_days=10,
            moderate_gap_max_days=30,
        )

        self.assertEqual(result["status"], "recent_activity")
        with self.assertRaises(ValueError):
            get_inactivity_status([], None, self.TODAY, 10, 10)


if __name__ == "__main__":
    unittest.main()
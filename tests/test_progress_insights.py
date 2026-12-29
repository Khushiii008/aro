from datetime import date
import unittest
from unittest.mock import patch

from backend.routes import progress as progress_route
from backend.services.progress_insights import generate_progress_insights


class ProgressInsightTests(unittest.TestCase):
    TODAY = date(2026, 7, 28)

    @staticmethod
    def _workout(record_id, logged_at, exercise="Squat", sets=3, reps=8, weight=40):
        return {
            "id": record_id,
            "exercise": exercise,
            "sets": sets,
            "reps": reps,
            "weight_kg": weight,
            "logged_at": logged_at,
        }

    def test_consistency_compares_unique_workout_days_with_weekly_target(self):
        history = [
            self._workout(4, "2026-07-22 10:00:00"),
            self._workout(3, "2026-07-15 10:00:00"),
            self._workout(2, "2026-07-08 10:00:00"),
            self._workout(1, "2026-07-01 10:00:00"),
            self._workout(5, "2026-07-22 11:00:00", exercise="Bench press"),
        ]

        result = generate_progress_insights(
            history, {"target_workout_days_per_week": 1}, self.TODAY
        )

        self.assertEqual(result["weekly_consistency"]["weeks"][-2]["workout_days"], 1)
        self.assertIn("met your target of 1 per week in 4 weeks", result["consistency"])

    def test_consistency_reports_below_target_without_claiming_it_was_met(self):
        history = [
            self._workout(2, "2026-07-20 10:00:00"),
            self._workout(1, "2026-07-05 10:00:00"),
        ]

        result = generate_progress_insights(
            history, {"target_workout_days_per_week": 2}, self.TODAY
        )

        self.assertIn("met your target of 2 per week in 0 weeks", result["consistency"])
        self.assertEqual(result["weekly_consistency"]["weeks"][-2]["status"], "below_target")

    def test_performance_comparison_uses_recorded_values_and_dates(self):
        history = [
            self._workout(2, "2026-07-20 10:00:00", sets=4, weight=45),
            self._workout(1, "2026-07-05 10:00:00", sets=3, weight=40),
        ]

        result = generate_progress_insights(
            history, {"primary_goal": "Strength"}, self.TODAY
        )

        self.assertIn("sets 3 to 4", result["performance"][0])
        self.assertIn("load 40 kg to 45 kg", result["performance"][0])
        self.assertIn("2026-07-05", result["performance"][0])
        self.assertIn("logged workouts only", result["performance"][0])
        self.assertIn("do not establish a strength improvement", result["goal_context"])

    def test_performance_insights_match_exercise_name_variants(self):
        history = [
            self._workout(2, "2026-07-20 10:00:00", exercise="PUSH ups", weight=45),
            self._workout(1, "2026-07-05 10:00:00", exercise="push-up", weight=40),
        ]

        result = generate_progress_insights(history, {"primary_goal": "Strength"}, self.TODAY)

        self.assertEqual(len(result["performance"]), 1)
        self.assertIn("For Push Up", result["performance"][0])
        self.assertIn("load 40 kg to 45 kg", result["performance"][0])

    def test_missing_profile_keeps_insights_limited_to_recorded_data(self):
        result = generate_progress_insights(
            [self._workout(1, "2026-07-20 10:00:00")], None, self.TODAY
        )

        self.assertIn("No weekly target is set", result["consistency"])
        self.assertIn("set a primary goal", result["goal_context"])
        self.assertIsNone(result["experience_context"])

    def test_insufficient_history_is_reported_transparently(self):
        result = generate_progress_insights([], None, self.TODAY)

        self.assertIn("No valid workout dates", result["consistency"])
        self.assertIn("not yet two dated entries", result["performance"][0])

    def test_old_history_does_not_count_as_recent_consistency(self):
        result = generate_progress_insights(
            [self._workout(1, "2025-01-01 10:00:00")],
            {"target_workout_days_per_week": 3},
            self.TODAY,
        )

        self.assertIn("No valid workout dates", result["consistency"])
        self.assertIn("cannot show whether you exercised without logging", result["consistency"])

    def test_member_route_uses_only_the_authenticated_members_data(self):
        first = {"id": 40, "username": "first", "role": "member"}
        second = {"id": 41, "username": "second", "role": "member"}
        first_history = [self._workout(2, "2026-07-20 10:00:00", weight=35), self._workout(1, "2026-07-05 10:00:00", weight=30)]
        second_history = [self._workout(4, "2026-07-20 10:00:00", weight=95), self._workout(3, "2026-07-05 10:00:00", weight=90)]
        with (
            patch.object(
                progress_route,
                "get_member_workout_history",
                side_effect=lambda user: first_history if user["id"] == 40 else second_history,
            ) as get_history,
            patch.object(progress_route, "get_fitness_profile", return_value=None),
        ):
            first_result = progress_route.get_member_progress(first)
            second_result = progress_route.get_member_progress(second)

        self.assertEqual(first_result["history"], first_history)
        self.assertEqual(second_result["history"], second_history)
        self.assertEqual(get_history.call_args_list[0].args[0], first)
        self.assertEqual(get_history.call_args_list[1].args[0], second)
        self.assertIn("30 kg to 35 kg", first_result["insights"]["performance"][0])
        self.assertIn("90 kg to 95 kg", second_result["insights"]["performance"][0])

    def test_flexibility_goal_does_not_claim_unmeasured_progress(self):
        result = generate_progress_insights(
            [], {"primary_goal": "Flexibility"}, self.TODAY
        )

        self.assertIn("do not include flexibility measures", result["goal_context"])


if __name__ == "__main__":
    unittest.main()

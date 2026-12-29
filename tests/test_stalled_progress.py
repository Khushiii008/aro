import unittest
from unittest.mock import patch

from backend.routes import progress as progress_route
from backend.routes import workout as workout_route
from backend.services.performance_trends import (
    analyze_performance_trends,
    detect_stalled_progress,
)


class StalledProgressTests(unittest.TestCase):
    @staticmethod
    def _sessions(exercise="Squat", earlier=None, recent=None):
        earlier = earlier or [(3, 8, 40)] * 3
        recent = recent or [(3, 8, 40)] * 3
        result = []
        for index, (sets, reps, weight) in enumerate(earlier + recent):
            result.append(
                {
                    "id": index + 1,
                    "exercise": exercise,
                    "sets": sets,
                    "reps": reps,
                    "weight_kg": weight,
                    "logged_at": f"2026-01-{index + 1:02d} 10:00:00",
                }
            )
        return result

    @staticmethod
    def _assess(history, profile=None):
        trends = analyze_performance_trends(history, profile)
        return detect_stalled_progress(trends, profile)

    def test_stable_metrics_across_sessions_flag_a_possible_plateau(self):
        result = self._assess(self._sessions(), {"primary_goal": "Strength"})
        item = result["items"][0]

        self.assertEqual(item["status"], "possible_plateau")
        self.assertEqual(item["exercise"], "Squat")
        self.assertTrue(any("load median 40 kg to 40 kg" in evidence for evidence in item["evidence"]))
        self.assertIn("6 dated sessions", item["explanation"])

    def test_improving_and_declining_sessions_are_not_flagged_as_plateaus(self):
        improving = self._sessions(
            earlier=[(3, 8, 40)] * 3,
            recent=[(4, 9, 45)] * 3,
        )
        declining = self._sessions(
            earlier=[(4, 9, 45)] * 3,
            recent=[(3, 8, 40)] * 3,
        )

        self.assertEqual(self._assess(improving)["items"][0]["status"], "not_stalled")
        self.assertEqual(self._assess(declining)["items"][0]["status"], "not_stalled")
        self.assertIn("No possible plateau", self._assess(improving)["summary"])

    def test_insufficient_history_is_not_mislabeled_as_stalled(self):
        result = self._assess(self._sessions()[:5], {"primary_goal": "Strength"})

        self.assertEqual(result["items"][0]["status"], "insufficient_data")
        self.assertIn("not enough comparable data", result["summary"])

    def test_missing_values_prevent_plateau_classification(self):
        history = self._sessions()
        for record in history[3:]:
            record["reps"] = None

        result = self._assess(history, {"primary_goal": "Strength"})

        self.assertEqual(result["items"][0]["status"], "insufficient_data")
        self.assertIn("reliable, comparable history", result["items"][0]["explanation"])

    def test_inconsistent_records_prevent_plateau_classification(self):
        history = self._sessions(
            earlier=[(3, 8, 40)] * 3,
            recent=[(3, 8, 40), (3, 8, 40), (3, 25, 40)],
        )

        trend = analyze_performance_trends(history, {"primary_goal": "General fitness"})[0]
        result = detect_stalled_progress([trend], {"primary_goal": "General fitness"})

        self.assertEqual(trend["trend"], "stable")
        self.assertFalse(trend["metric_comparisons"]["reps"]["consistent_spread"])
        self.assertEqual(result["items"][0]["status"], "insufficient_data")

    def test_single_unusual_session_does_not_produce_a_plateau(self):
        history = self._sessions(
            earlier=[(3, 8, 40)] * 3,
            recent=[(3, 8, 40), (3, 8, 40), (3, 8, 835)],
        )

        result = self._assess(history, {"primary_goal": "Strength"})

        self.assertEqual(result["items"][0]["status"], "insufficient_data")
        self.assertTrue(any("load median 40 kg to 40 kg" in evidence for evidence in result["items"][0]["evidence"]))

    def test_multiple_exercises_are_assessed_separately(self):
        stable = self._sessions("Squat")
        improving = self._sessions(
            "Bench press", earlier=[(3, 8, 40)] * 3, recent=[(4, 9, 45)] * 3
        )

        result = self._assess(stable + improving)

        self.assertEqual(
            {item["exercise"]: item["status"] for item in result["items"]},
            {"Bench Press": "not_stalled", "Squat": "possible_plateau"},
        )
        self.assertEqual(result["exercises"], ["Squat"])

    def test_explanation_uses_goal_and_experience_without_weight_advice(self):
        result = self._assess(
            self._sessions(),
            {"primary_goal": "Muscle building", "experience_level": "Beginner"},
        )
        explanation = result["items"][0]["explanation"].lower()

        self.assertIn("muscle-building", explanation)
        self.assertIn("beginner", explanation)
        self.assertIn("recovery", explanation)
        self.assertNotIn("increase weight", explanation)
        self.assertNotIn("train through pain", explanation)

    def test_member_progress_route_keeps_plateau_data_member_scoped(self):
        first = {"id": 71, "username": "one", "role": "member"}
        second = {"id": 72, "username": "two", "role": "member"}
        histories = {
            71: self._sessions("Squat"),
            72: self._sessions(
                "Curl", earlier=[(3, 8, 40)] * 3, recent=[(4, 9, 45)] * 3
            ),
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

        self.assertEqual(first_result["insights"]["stalled_progress"]["exercises"], ["Squat"])
        self.assertEqual(second_result["insights"]["stalled_progress"]["exercises"], [])
        self.assertEqual(get_history.call_args_list[0].args[0], first)
        self.assertEqual(get_history.call_args_list[1].args[0], second)

    def test_safety_pause_remains_unchanged(self):
        member = {"id": 73, "username": "member", "role": "member"}
        with (
            patch.object(workout_route, "get_workout_history", return_value=self._sessions()),
            patch.object(
                workout_route,
                "get_fitness_profile",
                return_value={"primary_goal": "Strength", "experience_level": "Beginner"},
            ),
        ):
            result = workout_route.get_workout_coaching(
                member,
                {"exercise": "Squat", "sets": 3, "reps": 8, "weight_kg": 40},
                {"requires_safety_review": True},
            )

        self.assertEqual(result["decision"]["decision"], "pause_progression")
        self.assertIn("paused for safety review", result["explanation"].lower())

    def test_no_history_has_a_clear_empty_state(self):
        result = detect_stalled_progress([], None)

        self.assertEqual(result["items"], [])
        self.assertEqual(result["exercises"], [])
        self.assertIn("No dated exercise sessions", result["summary"])


if __name__ == "__main__":
    unittest.main()

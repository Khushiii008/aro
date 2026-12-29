import unittest
from unittest.mock import patch

from backend.routes import progress as progress_route
from backend.services.performance_trends import analyze_performance_trends


class PerformanceTrendTests(unittest.TestCase):
    @staticmethod
    def _sessions(exercise="Squat", earlier=None, recent=None):
        earlier = earlier or [(3, 8, 40)] * 3
        recent = recent or [(4, 9, 45)] * 3
        sessions = []
        for index, values in enumerate(earlier + recent):
            sets, reps, weight = values
            sessions.append(
                {
                    "id": index + 1,
                    "exercise": exercise,
                    "sets": sets,
                    "reps": reps,
                    "weight_kg": weight,
                    "logged_at": f"2026-01-{index + 1:02d} 10:00:00",
                }
            )
        return sessions

    def test_improving_stable_and_declining_recorded_performance(self):
        improving = analyze_performance_trends(
            self._sessions(), {"primary_goal": "Strength"}
        )[0]
        stable = analyze_performance_trends(
            self._sessions(earlier=[(3, 8, 40)] * 3, recent=[(3, 8, 40)] * 3),
            {"primary_goal": "Strength"},
        )[0]
        declining = analyze_performance_trends(
            self._sessions(earlier=[(4, 9, 45)] * 3, recent=[(3, 8, 40)] * 3),
            {"primary_goal": "Strength"},
        )[0]

        self.assertEqual(improving["trend"], "improving")
        self.assertEqual(stable["trend"], "stable")
        self.assertEqual(declining["trend"], "declining")

    def test_requires_six_dated_sessions_and_repeated_metric_values(self):
        sparse = analyze_performance_trends(self._sessions()[:5], {})[0]
        missing_values = self._sessions()
        for session in missing_values[3:]:
            session["weight_kg"] = None
        missing = analyze_performance_trends(
            missing_values, {"primary_goal": "Strength"}
        )[0]

        missing_date = self._sessions()
        missing_date[0]["logged_at"] = None
        undated = analyze_performance_trends(
            missing_date, {"primary_goal": "Strength"}
        )[0]

        self.assertEqual(sparse["trend"], "insufficient_data")
        self.assertEqual(missing["trend"], "insufficient_data")
        self.assertEqual(undated["session_count"], 5)
        self.assertEqual(undated["trend"], "insufficient_data")
        self.assertIsNone(missing["metric_comparisons"]["weight_kg"])

    def test_different_exercises_are_never_combined(self):
        squat = self._sessions("Squat")
        bench = self._sessions(
            "Bench press", earlier=[(4, 9, 45)] * 3, recent=[(3, 8, 40)] * 3
        )

        trends = analyze_performance_trends(
            list(reversed(squat + bench)), {"primary_goal": "Strength"}
        )

        self.assertEqual(
            {item["exercise"]: item["trend"] for item in trends},
            {"Bench Press": "declining", "Squat": "improving"},
        )

    def test_plural_and_punctuation_variants_share_one_trend(self):
        sessions = self._sessions("push-up")
        for session in sessions[3:]:
            session["exercise"] = "PUSH ups"

        trends = analyze_performance_trends(sessions, {"primary_goal": "Strength"})

        self.assertEqual(len(trends), 1)
        self.assertEqual(trends[0]["exercise"], "Push Up")
        self.assertEqual(trends[0]["session_count"], 6)

    def test_history_is_sorted_chronologically_before_comparison(self):
        sessions = list(reversed(self._sessions()))

        trend = analyze_performance_trends(sessions, {"primary_goal": "Strength"})[0]

        self.assertEqual(trend["metric_comparisons"]["weight_kg"]["earlier_median"], 40)
        self.assertEqual(trend["metric_comparisons"]["weight_kg"]["recent_median"], 45)

    def test_single_extreme_entry_does_not_create_a_trend(self):
        for outlier in (835, 0):
            sessions = self._sessions(
                earlier=[(3, 8, 40)] * 3,
                recent=[(3, 8, 40), (3, 8, 40), (3, 8, outlier)],
            )
            with self.subTest(outlier=outlier):
                trend = analyze_performance_trends(
                    sessions, {"primary_goal": "Strength"}
                )[0]
                self.assertEqual(trend["trend"], "stable")
                self.assertEqual(
                    trend["metric_comparisons"]["weight_kg"]["recent_median"], 40
                )

    def test_weight_increase_alone_is_not_called_improving(self):
        sessions = self._sessions(
            earlier=[(3, 8, 40)] * 3,
            recent=[(3, 8, 45)] * 3,
        )

        strength = analyze_performance_trends(
            sessions, {"primary_goal": "Strength"}
        )[0]
        endurance = analyze_performance_trends(
            sessions, {"primary_goal": "Endurance"}
        )[0]

        self.assertEqual(strength["trend"], "mixed")
        self.assertEqual(endurance["trend"], "stable")
        self.assertIn("load alone is not treated as improvement", strength["explanation"])
        self.assertIn("emphasizes sets and reps", endurance["explanation"])

    def test_goal_and_experience_context_and_unmeasurable_flexibility(self):
        strength = analyze_performance_trends(
            self._sessions(),
            {"primary_goal": "Strength", "experience_level": "Beginner"},
        )[0]
        flexibility = analyze_performance_trends(
            self._sessions(), {"primary_goal": "Flexibility"}
        )[0]

        self.assertIn("strength goal", strength["explanation"].lower())
        self.assertIn("beginner", strength["explanation"].lower())
        self.assertEqual(flexibility["trend"], "goal_not_measurable")
        self.assertIn("do not measure flexibility", flexibility["explanation"])

    def test_member_progress_route_keeps_trends_member_scoped(self):
        first = {"id": 51, "username": "first", "role": "member"}
        second = {"id": 52, "username": "second", "role": "member"}
        first_history = self._sessions("Squat")
        second_history = self._sessions(
            "Curl", earlier=[(2, 10, 10)] * 3, recent=[(3, 12, 12)] * 3
        )
        with (
            patch.object(
                progress_route,
                "get_member_workout_history",
                side_effect=lambda user: first_history if user["id"] == 51 else second_history,
            ) as get_history,
            patch.object(progress_route, "get_fitness_profile", return_value=None),
        ):
            first_result = progress_route.get_member_progress(first)
            second_result = progress_route.get_member_progress(second)

        self.assertEqual(first_result["insights"]["performance_trends"][0]["exercise"], "Squat")
        self.assertEqual(second_result["insights"]["performance_trends"][0]["exercise"], "Curl")
        self.assertEqual(get_history.call_args_list[0].args[0], first)
        self.assertEqual(get_history.call_args_list[1].args[0], second)


if __name__ == "__main__":
    unittest.main()

import unittest
from unittest.mock import patch

from backend.routes import progress as progress_route
from backend.services.progress_insights import generate_long_term_summary


class LongTermSummaryTests(unittest.TestCase):
    @staticmethod
    def _insights(**changes):
        insights = {
            "weekly_consistency": {"pattern": "insufficient_history"},
            "performance_trends": [],
            "inactivity": {"status": "recent_activity", "days_since_last_workout": 2},
            "stalled_progress": {"items": []},
        }
        insights.update(changes)
        return insights

    def test_positive_consistency_and_performance_are_highlighted(self):
        insights = self._insights(
            weekly_consistency={"pattern": "consistent"},
            performance_trends=[{"exercise": "Squat", "trend": "improving"}],
        )

        result = generate_long_term_summary(
            insights,
            {"primary_goal": "Strength", "experience_level": "Beginner"},
        )

        self.assertEqual(len(result["positive_patterns"]), 2)
        self.assertIn("consistent recorded", result["positive_patterns"][0])
        self.assertIn("Squat", result["positive_patterns"][1])
        self.assertIn("Strength", result["profile_context"])
        self.assertFalse(result["limited_data"])

    def test_mixed_activity_gap_decline_and_plateau_are_prioritized(self):
        insights = self._insights(
            weekly_consistency={"pattern": "irregular"},
            performance_trends=[{"exercise": "Press", "trend": "declining"}],
            inactivity={"status": "moderate_gap", "days_since_last_workout": 12},
            stalled_progress={
                "items": [{"exercise": "Squat", "status": "possible_plateau"}]
            },
        )

        result = generate_long_term_summary(insights, {"primary_goal": "Muscle building"})

        self.assertEqual(len(result["areas_to_watch"]), 2)
        self.assertIn("12 days", result["areas_to_watch"][0])
        self.assertIn("vary across", result["areas_to_watch"][1])
        self.assertIn("What may need attention", result["summary"])

    def test_extended_gap_and_plateau_are_mentioned_when_relevant(self):
        insights = self._insights(
            inactivity={"status": "extended_gap", "days_since_last_workout": 35},
            stalled_progress={
                "items": [{"exercise": "Row", "status": "possible_plateau"}]
            },
        )

        result = generate_long_term_summary(insights, None)

        self.assertIn("35 days", result["areas_to_watch"][0])
        self.assertIn("Row", result["areas_to_watch"][1])
        self.assertIn("No goal or experience profile", result["profile_context"])

    def test_limited_history_and_missing_insights_are_handled(self):
        limited = generate_long_term_summary(self._insights(), None)
        unavailable = generate_long_term_summary(None, None)

        self.assertTrue(limited["limited_data"])
        self.assertIn("not enough comparable history", limited["summary"])
        self.assertTrue(unavailable["limited_data"])
        self.assertIn("could not be loaded", unavailable["summary"])

    def test_safety_flag_takes_priority_over_all_other_feedback(self):
        insights = self._insights(
            weekly_consistency={"pattern": "consistent"},
            performance_trends=[{"exercise": "Squat", "trend": "improving"}],
            inactivity={"status": "extended_gap", "days_since_last_workout": 40},
            stalled_progress={
                "items": [{"exercise": "Squat", "status": "possible_plateau"}]
            },
        )

        result = generate_long_term_summary(
            insights,
            {"primary_goal": "Strength"},
            {"requires_safety_review": True},
        )

        self.assertTrue(result["safety_priority"])
        self.assertEqual(result["positive_patterns"], [])
        self.assertEqual(result["areas_to_watch"], [])
        self.assertIn("progression remains paused", result["summary"])

    def test_member_route_summarizes_only_each_members_insights(self):
        first = {"id": 81, "username": "first", "role": "member"}
        second = {"id": 82, "username": "second", "role": "member"}
        first_history = [{"member_id": 81, "exercise": "Squat"}]
        second_history = [{"member_id": 82, "exercise": "Row"}]
        first_insights = self._insights(
            performance_trends=[{"exercise": "Squat", "trend": "improving"}]
        )
        second_insights = self._insights(
            stalled_progress={
                "items": [{"exercise": "Row", "status": "possible_plateau"}]
            }
        )
        with (
            patch.object(
                progress_route,
                "get_member_workout_history",
                side_effect=lambda user: first_history if user["id"] == 81 else second_history,
            ) as get_history,
            patch.object(progress_route, "get_fitness_profile", return_value=None),
            patch.object(
                progress_route,
                "generate_progress_insights",
                side_effect=[first_insights, second_insights],
            ) as make_insights,
        ):
            first_result = progress_route.get_member_progress(first)
            second_result = progress_route.get_member_progress(second)

        self.assertIn("Squat", first_result["long_term_summary"]["positive_patterns"][0])
        self.assertIn("Row", second_result["long_term_summary"]["areas_to_watch"][0])
        self.assertEqual(get_history.call_args_list[0].args[0], first)
        self.assertEqual(get_history.call_args_list[1].args[0], second)
        self.assertEqual(make_insights.call_count, 2)

    def test_progress_route_reuses_generated_insights_without_recalculating(self):
        member = {"id": 83, "username": "member", "role": "member"}
        insights = self._insights(weekly_consistency={"pattern": "consistent"})
        with (
            patch.object(progress_route, "get_member_workout_history", return_value=[]),
            patch.object(progress_route, "get_fitness_profile", return_value=None),
            patch.object(
                progress_route, "generate_progress_insights", return_value=insights
            ) as make_insights,
        ):
            result = progress_route.get_member_progress(member)

        make_insights.assert_called_once_with([], None)
        self.assertIs(result["insights"], insights)
        self.assertIn("consistent", result["long_term_summary"]["summary"])


if __name__ == "__main__":
    unittest.main()
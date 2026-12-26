import unittest
from unittest.mock import patch

from backend.routes import workout as workout_route
from backend.services.workout_progress import (
    build_weight_chart_data,
    get_exercise_options,
    get_recent_workouts,
)


class WorkoutProgressTests(unittest.TestCase):
    def setUp(self):
        self.history = [
            {
                "id": 3,
                "member_id": 12,
                "exercise": "Squat",
                "sets": 3,
                "reps": 8,
                "weight_kg": 50,
                "logged_at": "2026-01-03 10:00:00",
            },
            {
                "id": 2,
                "member_id": 12,
                "exercise": "Deadlift",
                "sets": 3,
                "reps": 5,
                "weight_kg": 70,
                "logged_at": "2026-01-02 10:00:00",
            },
            {
                "id": 1,
                "member_id": 12,
                "exercise": "squat",
                "sets": 3,
                "reps": 8,
                "weight_kg": 45,
                "logged_at": "2026-01-01 10:00:00",
            },
        ]

    def test_chart_data_is_chronological(self):
        chart_data = build_weight_chart_data(self.history, "Squat")

        self.assertEqual(
            [row["logged_at"] for row in chart_data],
            ["2026-01-01 10:00:00", "2026-01-03 10:00:00"],
        )
        self.assertEqual([row["weight_kg"] for row in chart_data], [45, 50])

    def test_exercise_selection_returns_only_matching_records(self):
        chart_data = build_weight_chart_data(self.history, "deadlift")

        self.assertEqual(len(chart_data), 1)
        self.assertEqual(chart_data[0]["weight_kg"], 70)
        self.assertEqual(get_exercise_options(self.history), ["Deadlift", "Squat"])

    def test_history_route_uses_only_authenticated_member_id(self):
        own_history = [{"member_id": 12, "exercise": "Squat"}]
        with patch.object(
            workout_route, "get_workout_history", return_value=own_history
        ) as get_history:
            result = workout_route.get_member_workout_history(
                {"id": 12, "username": "member", "role": "member"}
            )

        self.assertEqual(result, own_history)
        get_history.assert_called_once_with(12)

    def test_non_member_cannot_access_member_history(self):
        with patch.object(workout_route, "get_workout_history") as get_history:
            with self.assertRaises(PermissionError):
                workout_route.get_member_workout_history(
                    {"id": 12, "username": "trainer", "role": "trainer"}
                )
        get_history.assert_not_called()

    def test_empty_history_has_no_chart_or_exercise_options(self):
        self.assertEqual(get_exercise_options([]), [])
        self.assertEqual(build_weight_chart_data([], "Squat"), [])
        self.assertEqual(get_recent_workouts([]), [])

    def test_chart_skips_missing_values_instead_of_inventing_them(self):
        incomplete = [{"exercise": "Squat", "logged_at": "2026-01-01", "weight_kg": None}]

        self.assertEqual(build_weight_chart_data(incomplete, "Squat"), [])


if __name__ == "__main__":
    unittest.main()
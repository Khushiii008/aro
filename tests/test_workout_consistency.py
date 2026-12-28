from datetime import date, timedelta
import unittest

from backend.services.workout_consistency import track_workout_consistency


class WorkoutConsistencyTests(unittest.TestCase):
    TODAY = date(2026, 12, 16)  # Wednesday of the current partial week.

    def _records_for_completed_weeks(self, counts):
        current_monday = self.TODAY - timedelta(days=self.TODAY.weekday())
        records = []
        record_id = 1
        for index, count in enumerate(counts):
            week_start = current_monday - timedelta(weeks=7 - index)
            for day_offset in range(count):
                logged = week_start + timedelta(days=day_offset)
                records.append(
                    {
                        "id": record_id,
                        "exercise": "Squat",
                        "logged_at": f"{logged.isoformat()} 10:00:00",
                    }
                )
                record_id += 1
        return records

    def test_weekly_targets_are_compared_with_distinct_logged_days(self):
        history = self._records_for_completed_weeks([2] * 7)
        target_one = track_workout_consistency(history, 1, self.TODAY)
        target_three = track_workout_consistency(history, 3, self.TODAY)

        self.assertEqual(len(target_one["weeks"]), 8)
        self.assertTrue(all(week["status"] == "met_target" for week in target_one["weeks"][:-1]))
        self.assertTrue(all(week["status"] == "below_target" for week in target_three["weeks"][:-1]))

    def test_consistent_activity_pattern(self):
        result = track_workout_consistency(
            self._records_for_completed_weeks([2] * 7), 2, self.TODAY
        )

        self.assertEqual(result["pattern"], "consistent")

    def test_improving_activity_pattern(self):
        result = track_workout_consistency(
            self._records_for_completed_weeks([1, 1, 1, 1, 1, 2, 3]), 3, self.TODAY
        )

        self.assertEqual(result["pattern"], "improving")

    def test_declining_activity_pattern(self):
        result = track_workout_consistency(
            self._records_for_completed_weeks([1, 1, 1, 3, 2, 1, 1]), 3, self.TODAY
        )

        self.assertEqual(result["pattern"], "declining")

    def test_irregular_activity_pattern(self):
        result = track_workout_consistency(
            self._records_for_completed_weeks([1, 2, 1, 3, 2, 4, 1]), 3, self.TODAY
        )

        self.assertEqual(result["pattern"], "irregular")

    def test_duplicate_workouts_on_one_day_count_once(self):
        monday = self.TODAY - timedelta(days=self.TODAY.weekday())
        history = [
            {"logged_at": f"{monday.isoformat()} 08:00:00"},
            {"logged_at": f"{monday.isoformat()} 14:00:00"},
        ]

        result = track_workout_consistency(history, 3, self.TODAY)

        self.assertEqual(result["weeks"][-1]["workout_days"], 1)
        self.assertTrue(result["weeks"][-1]["is_current_week"])

    def test_incomplete_current_week_is_separate_from_completed_targets(self):
        current_monday = self.TODAY - timedelta(days=self.TODAY.weekday())
        history = self._records_for_completed_weeks([3] * 7)
        history.append({"logged_at": f"{current_monday.isoformat()} 10:00:00"})

        result = track_workout_consistency(history, 3, self.TODAY)
        current_week = result["weeks"][-1]

        self.assertEqual(current_week["workout_days"], 1)
        self.assertEqual(current_week["status"], "in_progress")
        self.assertTrue(current_week["is_current_week"])
        self.assertIn("still in progress", result["summary"])

    def test_missing_profile_target_is_not_assumed(self):
        result = track_workout_consistency(
            self._records_for_completed_weeks([1, 1, 1]), None, self.TODAY
        )

        self.assertIsNone(result["target_days_per_week"])
        self.assertTrue(all(week["status"] == "target_not_set" for week in result["weeks"]))
        self.assertIn("No weekly target is set", result["summary"])

    def test_missing_dates_and_sparse_history_are_handled_safely(self):
        result = track_workout_consistency(
            [{"logged_at": None}, {"logged_at": "not-a-date"}], 3, self.TODAY
        )

        self.assertEqual(result["pattern"], "insufficient_history")
        self.assertIn("No valid workout dates", result["summary"])
        self.assertEqual([week["workout_days"] for week in result["weeks"]], [0] * 8)
        self.assertEqual(result["undated_records"], 2)


if __name__ == "__main__":
    unittest.main()
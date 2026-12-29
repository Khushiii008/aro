import unittest

from backend.services.workout_progress import build_weight_chart_data, get_exercise_options
from backend.utils.exercises import exercise_key, normalize_exercise_name


class ExerciseNormalizationTests(unittest.TestCase):
    def test_case_whitespace_and_punctuation_have_one_canonical_name(self):
        variants = (
            "  PUSH-UP  ",
            "push   up",
            "Push_Up",
            "push ups",
            "PUSH---UPS",
        )

        self.assertEqual({normalize_exercise_name(value) for value in variants}, {"Push Up"})

    def test_common_plural_forms_are_normalized(self):
        examples = {
            "Jump Squats": "Jump Squat",
            "Bench presses": "Bench Press",
            "Kettlebell swings": "Kettlebell Swing",
            "Calf raises": "Calf Raise",
            "Dumbbell flies": "Dumbbell Fly",
        }
        for value, expected in examples.items():
            with self.subTest(value=value):
                self.assertEqual(normalize_exercise_name(value), expected)

    def test_unseen_exercise_names_use_the_same_general_rules(self):
        value = "  SINGLE-LEG   Glute Bridges  "
        self.assertEqual(normalize_exercise_name(value), "Single Leg Glute Bridge")
        self.assertEqual(exercise_key(value), "single leg glute bridge")
        self.assertEqual(normalize_exercise_name("conditioning series"), "Conditioning Series")

    def test_meaningful_variations_remain_distinct(self):
        distinct_pairs = (
            ("Squat", "Jump Squat"),
            ("Push-up", "Incline Push-up"),
            ("Bench Press", "Incline Bench Press"),
        )
        for base, variation in distinct_pairs:
            with self.subTest(base=base, variation=variation):
                self.assertNotEqual(exercise_key(base), exercise_key(variation))

    def test_history_options_and_charts_merge_legacy_variants(self):
        history = [
            {"exercise": "PUSH-UP", "logged_at": "2026-02-01", "weight_kg": 20},
            {"exercise": "push ups", "logged_at": "2026-02-02", "weight_kg": 22},
            {"exercise": "Incline Push-up", "logged_at": "2026-02-03", "weight_kg": 15},
        ]

        self.assertEqual(get_exercise_options(history), ["Incline Push Up", "Push Up"])
        self.assertEqual(
            [row["weight_kg"] for row in build_weight_chart_data(history, "push up")],
            [20, 22],
        )


if __name__ == "__main__":
    unittest.main()

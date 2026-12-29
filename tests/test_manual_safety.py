import unittest

from backend.routes.workout import review_manual_workout


class ManualSafetyTests(unittest.TestCase):
    def test_manual_safety_note_uses_shared_detector(self):
        result = review_manual_workout(
            {"exercise": "Squat", "sets": 3, "reps": 8, "weight_kg": 40},
            "My knee pains during exercise.",
        )

        self.assertTrue(result["validation_result"]["is_valid"])
        self.assertTrue(result["safety_result"]["pain_detected"])
        self.assertEqual(result["safety_result"]["body_parts"], ["knee"])

    def test_manual_entry_uses_canonical_display_name(self):
        result = review_manual_workout(
            {"exercise": "  PUSH-ups ", "sets": 3, "reps": 8, "weight_kg": 40}
        )

        self.assertEqual(result["workout_data"]["exercise"], "Push Up")
        self.assertTrue(result["validation_result"]["is_valid"])

    def test_manual_exercise_text_cannot_bypass_emergency_check(self):
        result = review_manual_workout(
            {"exercise": "Squat, I have chest pressure", "sets": 3, "reps": 8, "weight_kg": 40}
        )

        self.assertTrue(result["safety_result"]["emergency_detected"])

    def test_manual_negation_does_not_raise_warning(self):
        result = review_manual_workout(
            {"exercise": "Squat", "sets": 3, "reps": 8, "weight_kg": 40},
            "Aaj mujhe koi pain nahi hai.",
        )

        self.assertFalse(result["safety_result"]["requires_safety_review"])


if __name__ == "__main__":
    unittest.main()

import unittest

from backend.utils.validators import (
    assess_weight_entry,
    weight_confirmation_required,
)


class WeightEntryWarningTests(unittest.TestCase):
    def _workout(self, exercise="Squat", weight_kg=40):
        return {
            "exercise": exercise,
            "sets": 3,
            "reps": 8,
            "weight_kg": weight_kg,
        }

    def test_normal_entry_is_not_suspicious(self):
        history = [{"exercise": "Squat", "weight_kg": 35}]

        self.assertFalse(assess_weight_entry(self._workout(), history)["is_suspicious"])
        self.assertFalse(weight_confirmation_required(self._workout(), history))

    def test_835_kg_after_40_kg_is_flagged(self):
        history = [{"exercise": "Squat", "weight_kg": 40}]
        result = assess_weight_entry(self._workout(weight_kg=835), history)

        self.assertTrue(result["is_suspicious"])
        self.assertEqual(result["previous_weight_kg"], 40)
        self.assertGreaterEqual(len(result["reasons"]), 1)

    def test_weight_history_matches_punctuation_and_plural_variants(self):
        history = [{"exercise": "push-up", "weight_kg": 40}]
        result = assess_weight_entry(self._workout("PUSH ups", 150), history)

        self.assertEqual(result["previous_weight_kg"], 40)
        self.assertTrue(result["is_suspicious"])

    def test_legitimate_weight_increase_is_not_flagged(self):
        history = [{"exercise": "Squat", "weight_kg": 40}]

        self.assertFalse(assess_weight_entry(self._workout(weight_kg=45), history)["is_suspicious"])

    def test_confirmation_allows_the_member_to_keep_entered_weight(self):
        history = [{"exercise": "Squat", "weight_kg": 40}]
        workout = self._workout(weight_kg=835)

        self.assertTrue(weight_confirmation_required(workout, history))
        self.assertFalse(weight_confirmation_required(workout, history, confirmed=True))
        self.assertEqual(workout["weight_kg"], 835)

    def test_corrected_weight_is_reassessed_before_saving(self):
        history = [{"exercise": "Squat", "weight_kg": 40}]
        corrected = self._workout(weight_kg=45)

        self.assertFalse(weight_confirmation_required(corrected, history))
        self.assertEqual(corrected["weight_kg"], 45)

    def test_member_without_history_can_save_normal_weight(self):
        workout = self._workout(weight_kg=40)
        result = assess_weight_entry(workout, [])

        self.assertFalse(result["is_suspicious"])
        self.assertIsNone(result["previous_weight_kg"])
        self.assertFalse(weight_confirmation_required(workout, []))

    def test_high_weight_is_flagged_even_without_history(self):
        result = assess_weight_entry(self._workout(weight_kg=835), [])

        self.assertTrue(result["is_suspicious"])
        self.assertIsNone(result["previous_weight_kg"])


if __name__ == "__main__":
    unittest.main()

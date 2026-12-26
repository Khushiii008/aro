import unittest

from backend.services.safety import detect_pain


class PainDetectionTests(unittest.TestCase):
    def test_detects_english_pain_and_body_part(self):
        result = detect_pain("My shoulder is aching after training.")
        self.assertTrue(result["pain_detected"])
        self.assertEqual(result["body_parts"], ["shoulder"])
        self.assertTrue(result["requires_safety_review"])

    def test_detects_hindi_pain(self):
        result = detect_pain("\u092e\u0947\u0930\u0947 \u0918\u0941\u091f\u0928\u0947 \u092e\u0947\u0902 \u0926\u0930\u094d\u0926 \u0939\u0948\u0964")
        self.assertTrue(result["pain_detected"])
        self.assertEqual(result["body_parts"], ["knee"])

    def test_detects_hinglish_pain_and_transliteration(self):
        result = detect_pain("Mere kandhe mein dard ho raha hai.")
        self.assertTrue(result["pain_detected"])
        self.assertEqual(result["body_parts"], ["shoulder"])

    def test_detects_multiple_normalized_body_parts(self):
        result = detect_pain("My lower back and knees hurt.")
        self.assertEqual(result["body_parts"], ["lower back", "knee"])

    def test_english_negations_do_not_trigger(self):
        for text in ("My shoulder doesn't hurt.", "My shoulder does not hurt.", "I have no pain."):
            with self.subTest(text=text):
                result = detect_pain(text)
                self.assertFalse(result["pain_detected"])
                self.assertEqual(result["detected_keywords"], [])
                self.assertFalse(result["requires_safety_review"])

    def test_hindi_negation_does_not_trigger(self):
        result = detect_pain("\u092e\u0947\u0930\u0947 \u0915\u0902\u0927\u0947 \u092e\u0947\u0902 \u0926\u0930\u094d\u0926 \u0928\u0939\u0940\u0902 \u0939\u0948\u0964")
        self.assertFalse(result["pain_detected"])
        self.assertEqual(result["body_parts"], [])

    def test_hinglish_negation_does_not_trigger(self):
        result = detect_pain("Mere kandhe mein dard nahi hai.")
        self.assertFalse(result["pain_detected"])
        self.assertFalse(result["requires_safety_review"])

    def test_body_part_without_pain_is_not_a_false_positive(self):
        result = detect_pain("I trained shoulders and knees today.")
        self.assertFalse(result["pain_detected"])
        self.assertEqual(result["body_parts"], [])

    def test_pain_without_body_part_requires_review(self):
        result = detect_pain("My whole body hurts.")
        self.assertTrue(result["pain_detected"])
        self.assertEqual(result["body_parts"], [])
        self.assertTrue(result["requires_safety_review"])

    def test_transliterated_variations_and_multiple_parts(self):
        result = detect_pain("Meri kalai aur kohni mein dard hai.")
        self.assertEqual(result["body_parts"], ["wrist", "elbow"])

    def test_negated_part_is_excluded_when_another_part_hurts(self):
        result = detect_pain("My shoulder doesn't hurt, but my knee hurts.")
        self.assertTrue(result["pain_detected"])
        self.assertEqual(result["body_parts"], ["knee"])

    def test_empty_and_invalid_inputs_are_safe(self):
        for text in ("", "  ", None, 42):
            with self.subTest(text=text):
                self.assertEqual(
                    detect_pain(text),
                    {"pain_detected": False, "detected_keywords": [],
                     "body_parts": [], "requires_safety_review": False},
                )


if __name__ == "__main__":
    unittest.main()
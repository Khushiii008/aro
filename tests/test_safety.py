import unittest

from backend.services.safety import assess_safety, detect_pain, safety_guidance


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


class ExpandedSafetyTests(unittest.TestCase):
    def test_body_parts_and_natural_english_variations(self):
        examples = {
            "knee": "My knee pains during the exercise.",
            "shoulder": "I have sharp pain in my shoulder.",
            "back": "My back hurts after squats.",
            "neck": "A sudden ache in my neck.",
            "wrist": "I feel shooting pain around my wrist.",
            "ankle": "My ankle is swollen and I cannot bear weight.",
            "hip": "There is throbbing pain in my hip.",
        }
        for expected, text in examples.items():
            with self.subTest(text=text):
                result = assess_safety(text)
                self.assertTrue(result["pain_detected"])
                self.assertIn(expected, result["body_parts"])
                self.assertFalse(result["emergency_detected"])

    def test_muscle_joint_cramp_and_movement_limitations(self):
        for text in (
            "My muscle is burning after exercise.",
            "I have joint pain during exercise.",
            "My calf is cramping.",
            "My shoulder is injured and difficult to move.",
            "Mere ghutne mein dard hai.",
            "Exercise karte waqt seene mein dard ho raha hai.",
        ):
            with self.subTest(text=text):
                self.assertTrue(assess_safety(text)["pain_detected"])

    def test_negated_english_hindi_and_hinglish_are_clear(self):
        for text in (
            "Today I have no pain.",
            "My knee does not hurt.",
            "Aaj mujhe koi pain nahi hai.",
            "Mere kandhe mein dard nahi hai.",
            "No chest pain or pressure.",
            "I am not fainting.",
        ):
            with self.subTest(text=text):
                result = assess_safety(text)
                self.assertFalse(result["requires_safety_review"])
                self.assertFalse(result["emergency_detected"])

    def test_emergency_categories_are_distinct_from_ordinary_pain(self):
        examples = {
            "chest_pain_or_pressure": "I have pressure in my chest.",
            "difficulty_breathing": "I have severe difficulty breathing.",
            "fainting_or_unconsciousness": "I just fainted during exercise.",
            "stroke_like_symptoms": "My face is drooping and speech is slurred.",
            "severe_bleeding": "I have severe bleeding that will not stop.",
            "severe_allergic_reaction": "My lips are swelling after an allergic reaction.",
            "seizure_or_choking": "Someone is choking.",
        }
        for category, text in examples.items():
            with self.subTest(text=text):
                result = assess_safety(text)
                self.assertTrue(result["emergency_detected"])
                self.assertIn(category, result["emergency_keywords"])

        ordinary = assess_safety("My knee hurts after squats.")
        self.assertTrue(ordinary["pain_detected"])
        self.assertFalse(ordinary["emergency_detected"])

    def test_emergency_guidance_is_immediate_and_localized(self):
        result = assess_safety("Chest pressure.")
        guidance = safety_guidance(result, "Chest pressure.")
        self.assertIn("112", guidance)
        self.assertIn("cannot diagnose", guidance)
        self.assertIn("immediate", guidance)

        hindi = safety_guidance(result, "", "hi-IN")
        self.assertIn("112", hindi)
        self.assertIn("Aro", hindi)
        self.assertNotIn("à¤", hindi)

        pain = safety_guidance(assess_safety("My knee hurts."), "My knee hurts.")
        self.assertIn("do not push through pain", pain)
        self.assertNotIn("112", pain)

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

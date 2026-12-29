import unittest
from unittest.mock import patch

from backend.routes import voice


VALID_WORKOUT = {
    "exercise": "Squat",
    "sets": 3,
    "reps": 8,
    "weight_kg": 40,
}


class VoiceSafetyIntegrationTests(unittest.TestCase):
    def run_pipeline(self, transcript, workout_data=None):
        with (
            patch.object(voice, "transcribe_audio", return_value={"transcript": transcript}),
            patch.object(voice, "parse_workout_transcript", return_value=workout_data or VALID_WORKOUT) as parser,
        ):
            result = voice.process_voice_workout(b"audio", "test-key")
        return result, parser

    def test_pain_with_valid_workout_is_preserved_and_flagged(self):
        transcript = "My shoulder hurts. I did 3 squats at 40 kg."
        result, parser = self.run_pipeline(transcript)

        parser.assert_called_once_with(transcript, "test-key")
        self.assertEqual(result["workout_data"], VALID_WORKOUT)
        self.assertTrue(result["validation_result"]["is_valid"])
        self.assertTrue(result["safety_result"]["requires_safety_review"])
        self.assertEqual(result["safety_result"]["body_parts"], ["shoulder"])

    def test_voice_exercise_name_is_canonicalized(self):
        result, _ = self.run_pipeline(
            "I did push ups.",
            {**VALID_WORKOUT, "exercise": "  PUSH---UPS  "},
        )

        self.assertEqual(result["workout_data"]["exercise"], "Push Up")

    def test_pain_without_body_part_still_requires_review(self):
        result, _ = self.run_pipeline("I feel pain after the workout.")

        self.assertTrue(result["safety_result"]["pain_detected"])
        self.assertTrue(result["safety_result"]["requires_safety_review"])
        self.assertEqual(result["safety_result"]["body_parts"], [])

    def test_no_pain_keeps_existing_workout_processing(self):
        result, _ = self.run_pipeline("I did squats today.")

        self.assertEqual(result["workout_data"], VALID_WORKOUT)
        self.assertTrue(result["validation_result"]["is_valid"])
        self.assertFalse(result["safety_result"]["requires_safety_review"])

    def test_negated_pain_does_not_require_review(self):
        result, _ = self.run_pipeline("My shoulder doesn't hurt. I did squats.")

        self.assertFalse(result["safety_result"]["pain_detected"])
        self.assertFalse(result["safety_result"]["requires_safety_review"])
        self.assertEqual(result["workout_data"], VALID_WORKOUT)

    def test_emergency_stops_before_llm_workout_parse(self):
        result, parser = self.run_pipeline("I have chest pressure.")

        parser.assert_not_called()
        self.assertTrue(result["safety_result"]["emergency_detected"])
        self.assertTrue(result["safety_result"]["requires_safety_review"])
        self.assertIsNone(result["workout_data"])

    def test_preserves_saaras_language_metadata(self):
        transcription = {
            "transcript": "Mere kandhe mein dard hai.",
            "language_code": "hi-IN",
            "language_probability": 0.94,
        }
        with (
            patch.object(voice, "transcribe_audio", return_value=transcription),
            patch.object(voice, "parse_workout_transcript", return_value=VALID_WORKOUT),
        ):
            result = voice.process_voice_workout(b"audio", "test-key")

        self.assertEqual(result["language_code"], "hi-IN")
        self.assertEqual(result["language_probability"], 0.94)
    def test_no_transcript_skips_parser_and_preserves_result_fields(self):
        with (
            patch.object(voice, "transcribe_audio", return_value={"transcript": ""}),
            patch.object(voice, "parse_workout_transcript") as parser,
        ):
            result = voice.process_voice_workout(b"audio", "test-key")

        parser.assert_not_called()
        self.assertEqual(result["error"], "No transcript detected")
        self.assertEqual(
            set(result) - {"error"},
            {"transcript", "language_code", "language_probability", "workout_data", "validation_result", "safety_result"},
        )
        self.assertFalse(result["safety_result"]["requires_safety_review"])

    def test_transcription_error_does_not_expose_exception_details(self):
        with patch.object(voice, "transcribe_audio", side_effect=RuntimeError("secret detail")):
            result = voice.process_voice_workout(b"audio", "test-key")

        self.assertEqual(
            result["error"],
            "We couldn't transcribe that recording. Please try again or use manual entry.",
        )
        self.assertNotIn("secret detail", str(result))
        self.assertIn("safety_result", result)


if __name__ == "__main__":
    unittest.main()

import base64
import io
import wave
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from backend.services.text_to_speech import get_or_synthesize_speech, synthesize_speech


def make_wav_bytes():
    output = io.BytesIO()
    with wave.open(output, "wb") as audio_file:
        audio_file.setnchannels(1)
        audio_file.setsampwidth(2)
        audio_file.setframerate(8000)
        audio_file.writeframes(b"\x00\x00" * 80)
    return output.getvalue()


class TextToSpeechTests(unittest.TestCase):
    def test_success_decodes_audio_and_uses_explicit_bulbul_settings(self):
        expected_audio = make_wav_bytes()
        response = SimpleNamespace(audios=[base64.b64encode(expected_audio).decode("ascii")])

        with patch("backend.services.text_to_speech.SarvamAI") as sarvam:
            sarvam.return_value.text_to_speech.convert.return_value = response
            audio = synthesize_speech("Maintain your current load.", "test-key")

        self.assertEqual(audio, expected_audio)
        sarvam.assert_called_once_with(api_subscription_key="test-key")
        sarvam.return_value.text_to_speech.convert.assert_called_once_with(
            text="Maintain your current load.",
            model="bulbul:v3",
            speaker="shubh",
            language_code="en-IN",
            output_audio_codec="wav",
        )

    def test_hindi_language_code_is_passed_to_bulbul(self):
        expected_audio = make_wav_bytes()
        response = SimpleNamespace(audios=[base64.b64encode(expected_audio).decode("ascii")])

        with patch("backend.services.text_to_speech.SarvamAI") as sarvam:
            sarvam.return_value.text_to_speech.convert.return_value = response
            audio = synthesize_speech("\u092e\u094c\u091c\u0942\u0926\u093e \u0935\u091c\u093c\u0928 \u092c\u0928\u093e\u090f \u0930\u0916\u0947\u0902\u0964", "test-key", "hi-IN")

        self.assertEqual(audio, expected_audio)
        self.assertEqual(
            sarvam.return_value.text_to_speech.convert.call_args.kwargs["language_code"],
            "hi-IN",
        )

    def test_matching_cached_audio_prevents_repeated_tts_calls(self):
        cache = {}
        expected_audio = make_wav_bytes()
        with patch(
            "backend.services.text_to_speech.synthesize_speech",
            return_value=expected_audio,
        ) as synthesize:
            first = get_or_synthesize_speech(cache, "Keep the load.", "test-key", "en-IN")
            second = get_or_synthesize_speech(cache, "Keep the load.", "test-key", "en-IN")

        self.assertEqual(first, expected_audio)
        self.assertEqual(second, expected_audio)
        synthesize.assert_called_once_with("Keep the load.", "test-key", "en-IN")
    def test_empty_text_is_rejected_without_api_call(self):
        with patch("backend.services.text_to_speech.SarvamAI") as sarvam:
            with self.assertRaisesRegex(ValueError, "must not be empty"):
                synthesize_speech("  ", "test-key")
        sarvam.assert_not_called()

    def test_api_failure_does_not_expose_exception_details(self):
        with patch("backend.services.text_to_speech.SarvamAI") as sarvam:
            sarvam.return_value.text_to_speech.convert.side_effect = RuntimeError(
                "request failed with test-key"
            )
            with self.assertRaises(RuntimeError) as raised:
                synthesize_speech("Hello.", "test-key")

        self.assertEqual(str(raised.exception), "Sarvam text-to-speech request failed")
        self.assertNotIn("test-key", str(raised.exception))

    def test_malformed_audio_responses_are_rejected(self):
        malformed_responses = (
            SimpleNamespace(audios=[]),
            SimpleNamespace(audios=["not-base64!"]),
            SimpleNamespace(audios=[base64.b64encode(b"not a wav").decode("ascii")]),
        )
        for response in malformed_responses:
            with self.subTest(response=response):
                with patch("backend.services.text_to_speech.SarvamAI") as sarvam:
                    sarvam.return_value.text_to_speech.convert.return_value = response
                    with self.assertRaisesRegex(ValueError, "malformed"):
                        synthesize_speech("Hello.", "test-key")


if __name__ == "__main__":
    unittest.main()
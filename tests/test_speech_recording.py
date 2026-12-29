import io
import wave
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from backend.routes import voice
from backend.services import speech_to_text


def make_wav(seconds: int) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as recording:
        recording.setnchannels(1)
        recording.setsampwidth(2)
        recording.setframerate(16000)
        recording.writeframes(b"\0\0" * (16000 * seconds))
    return buffer.getvalue()


def test_transcribe_rejects_recordings_over_saaras_rest_limit():
    with patch.object(speech_to_text, "SarvamAI") as client:
        with pytest.raises(speech_to_text.AudioDurationLimitError):
            speech_to_text.transcribe_audio(make_wav(31), "test-key")

    client.assert_not_called()


def test_transcribe_uses_saaras_codemix_with_automatic_language_detection():
    client = MagicMock()
    client.speech_to_text.transcribe.return_value = SimpleNamespace(
        transcript="Maine squats kiye", language_code="hi-IN", language_probability=0.9
    )
    with patch.object(speech_to_text, "SarvamAI", return_value=client):
        result = speech_to_text.transcribe_audio(make_wav(2), "test-key")

    request = client.speech_to_text.transcribe.call_args.kwargs
    assert request["model"] == "saaras:v4"
    assert request["mode"] == "codemix"
    assert request["language_code"] == "unknown"
    assert "input_audio_codec" not in request
    assert result["language_code"] == "hi-IN"


def test_voice_pipeline_returns_friendly_error_for_long_audio():
    result = voice.process_voice_workout(make_wav(31), "test-key")

    assert result["error"] == (
        "Recording is longer than Saaras's 30-second limit. Please record a shorter update."
    )
    assert "test-key" not in str(result)

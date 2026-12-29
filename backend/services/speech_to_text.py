from io import BytesIO

import wave

from sarvamai import SarvamAI


MAX_RECORDING_SECONDS = 30


class AudioDurationLimitError(ValueError):
    """Raised when an audio recording exceeds Saaras REST's duration limit."""


def _check_recording_duration(audio_bytes: bytes) -> None:
    """Reject Streamlit WAV recordings that exceed Saaras REST's 30-second cap."""
    try:
        with wave.open(BytesIO(audio_bytes), "rb") as recording:
            frame_rate = recording.getframerate()
            duration = recording.getnframes() / frame_rate if frame_rate else 0
    except (wave.Error, EOFError):
        return

    if duration > MAX_RECORDING_SECONDS:
        raise AudioDurationLimitError


def transcribe_audio(audio_bytes: bytes, api_key: str) -> dict:
    """Transcribe recorded WAV audio using Sarvam Saaras v4."""

    _check_recording_duration(audio_bytes)
    client = SarvamAI(api_subscription_key=api_key)

    response = client.speech_to_text.transcribe(
        file=("recording.wav", BytesIO(audio_bytes), "audio/wav"),
        model="saaras:v4",
        mode="codemix",
        language_code="unknown",
    )

    return {
        "transcript": (response.transcript or "").strip(),
        "language_code": response.language_code,
        "language_probability": response.language_probability,
    }

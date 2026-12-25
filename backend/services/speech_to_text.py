from io import BytesIO

from sarvamai import SarvamAI


def transcribe_audio(audio_bytes: bytes, api_key: str) -> dict:
    """Transcribe recorded WAV audio using Sarvam Saaras v4."""

    client = SarvamAI(api_subscription_key=api_key)

    response = client.speech_to_text.transcribe(
        file=("recording.wav", BytesIO(audio_bytes), "audio/wav"),
        model="saaras:v4",
        mode="codemix",
        language_code="unknown",
        input_audio_codec="wav",
    )

    return {
        "transcript": (response.transcript or "").strip(),
        "language_code": response.language_code,
        "language_probability": response.language_probability,
    }

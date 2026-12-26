import base64
import binascii
import io
import wave
from collections.abc import MutableMapping

from sarvamai import SarvamAI


MODEL = "bulbul:v3"
SPEAKER = "shubh"
LANGUAGE_CODE = "en-IN"
SUPPORTED_LANGUAGE_CODES = {"en-IN", "hi-IN"}


def synthesize_speech(
    text: str,
    api_key: str,
    language_code: str = LANGUAGE_CODE,
) -> bytes:
    """Synthesize coaching speech and return validated WAV audio bytes."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Speech text must not be empty")
    if not isinstance(api_key, str) or not api_key:
        raise ValueError("Sarvam API key is required")
    if not isinstance(language_code, str) or language_code not in SUPPORTED_LANGUAGE_CODES:
        raise ValueError("Unsupported speech language")

    try:
        client = SarvamAI(api_subscription_key=api_key)
        response = client.text_to_speech.convert(
            text=text.strip(),
            model=MODEL,
            speaker=SPEAKER,
            language_code=language_code,
            output_audio_codec="wav",
        )
    except Exception:
        raise RuntimeError("Sarvam text-to-speech request failed") from None

    audios = getattr(response, "audios", None)
    if not isinstance(audios, list) or not audios or not isinstance(audios[0], str):
        raise ValueError("Sarvam returned a malformed audio response")

    try:
        audio_bytes = base64.b64decode(audios[0], validate=True)
        with wave.open(io.BytesIO(audio_bytes), "rb") as audio_file:
            if audio_file.getnframes() <= 0:
                raise ValueError
    except (binascii.Error, EOFError, TypeError, ValueError, wave.Error):
        raise ValueError("Sarvam returned malformed WAV audio") from None

    return audio_bytes


def get_or_synthesize_speech(
    cache: MutableMapping,
    text: str,
    api_key: str,
    language_code: str = LANGUAGE_CODE,
) -> bytes:
    """Reuse matching coaching audio from a mutable session-state mapping."""
    cache_key = (text, language_code)
    cached_audio = cache.get("coaching_audio")
    if (
        cache.get("coaching_audio_cache_key") == cache_key
        and isinstance(cached_audio, bytes)
    ):
        return cached_audio

    audio_bytes = synthesize_speech(text, api_key, language_code)
    cache["coaching_audio"] = audio_bytes
    cache["coaching_audio_cache_key"] = cache_key
    return audio_bytes
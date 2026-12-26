from backend.services.llm_parser import parse_workout_transcript
from backend.services.safety import detect_pain
from backend.services.speech_to_text import transcribe_audio
from backend.utils.validators import validate_workout_data


_CLEAR_SAFETY_RESULT = {
    "pain_detected": False,
    "detected_keywords": [],
    "body_parts": [],
    "requires_safety_review": False,
}


def process_voice_workout(audio_bytes: bytes, api_key: str) -> dict:
    """Transcribe audio, screen for pain, parse workout details, and validate."""
    result = {
        "transcript": None,
        "language_code": None,
        "language_probability": None,
        "workout_data": None,
        "validation_result": None,
        "safety_result": dict(_CLEAR_SAFETY_RESULT),
    }

    try:
        transcription = transcribe_audio(audio_bytes, api_key)
    except Exception:
        return {**result, "error": "Audio transcription failed"}

    transcript = (transcription.get("transcript") or "").strip()
    result["transcript"] = transcript
    result["language_code"] = transcription.get("language_code")
    result["language_probability"] = transcription.get("language_probability")
    result["safety_result"] = detect_pain(transcript)
    if not transcript:
        return {**result, "error": "No transcript detected"}

    try:
        workout_data = parse_workout_transcript(transcript, api_key)
    except Exception:
        return {**result, "error": "Workout parsing failed"}

    result["workout_data"] = workout_data
    if not isinstance(workout_data, dict):
        return {**result, "error": "Workout parser returned invalid data"}

    try:
        result["validation_result"] = validate_workout_data(workout_data)
    except Exception:
        return {**result, "error": "Workout validation failed"}
    return result
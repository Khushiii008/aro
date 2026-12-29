from backend.services.llm_parser import parse_workout_transcript
from backend.services.safety import assess_safety
from backend.services.speech_to_text import AudioDurationLimitError, transcribe_audio
from backend.utils.exercises import normalize_exercise_name
from backend.utils.validators import validate_workout_data


_CLEAR_SAFETY_RESULT = {
    "pain_detected": False,
    "detected_keywords": [],
    "body_parts": [],
    "requires_safety_review": False,
    "emergency_detected": False,
    "emergency_keywords": [],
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
    except AudioDurationLimitError:
        return {
            **result,
            "error": "Recording is longer than Saaras's 30-second limit. Please record a shorter update.",
        }
    except Exception:
        return {
            **result,
            "error": "We couldn't transcribe that recording. Please try again or use manual entry.",
        }

    transcript = (transcription.get("transcript") or "").strip()
    result["transcript"] = transcript
    result["language_code"] = transcription.get("language_code")
    result["language_probability"] = transcription.get("language_probability")
    result["safety_result"] = assess_safety(transcript)
    if not transcript:
        return {**result, "error": "No transcript detected"}
    if result["safety_result"]["emergency_detected"]:
        return result

    try:
        workout_data = parse_workout_transcript(transcript, api_key)
    except Exception:
        return {
            **result,
            "error": "We couldn't extract the workout details. Please try again or use manual entry.",
        }

    result["workout_data"] = workout_data
    if not isinstance(workout_data, dict):
        return {**result, "error": "Workout parser returned invalid data"}

    workout_data = dict(workout_data)
    if isinstance(workout_data.get("exercise"), str):
        workout_data["exercise"] = normalize_exercise_name(workout_data["exercise"])
    result["workout_data"] = workout_data

    try:
        result["validation_result"] = validate_workout_data(workout_data)
    except Exception:
        return {**result, "error": "Workout validation failed"}
    return result

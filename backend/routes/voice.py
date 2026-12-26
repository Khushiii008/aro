from backend.services.llm_parser import parse_workout_transcript
from backend.services.speech_to_text import transcribe_audio
from backend.utils.validators import validate_workout_data


def process_voice_workout(audio_bytes: bytes, api_key: str) -> dict:
    """Transcribe audio, parse workout details, and validate the parsed data."""
    result = {
        "transcript": None,
        "workout_data": None,
        "validation_result": None,
    }

    try:
        transcription = transcribe_audio(audio_bytes, api_key)
    except Exception:
        return {**result, "error": "Audio transcription failed"}

    transcript = (transcription.get("transcript") or "").strip()
    result["transcript"] = transcript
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
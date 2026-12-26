import json

from sarvamai import SarvamAI


def parse_workout_transcript(transcript: str, api_key: str) -> dict:
    """Extract exercise, sets, reps, and weight_kg from a workout transcript."""
    client = SarvamAI(api_subscription_key=api_key)

    try:
        response = client.chat.completions_v2(
            model="sarvam-105b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Extract workout information from the transcript and return "
                        "only a JSON object with keys exercise, sets, reps, and "
                        "weight_kg. Use null for any value not stated."
                    ),
                },
                {"role": "user", "content": transcript},
            ],
            response_format={"type": "json_object"},
            temperature=0,
        )
    except Exception as exc:
        raise RuntimeError("Sarvam workout parsing request failed") from exc

    content = response.choices[0].message.content
    try:
        return json.loads(content)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Sarvam returned invalid workout JSON") from exc
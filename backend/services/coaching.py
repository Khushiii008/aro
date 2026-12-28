import re

from backend.services.workout_engine import (
    MAINTAIN_CURRENT_LOAD,
    MORE_DATA_NEEDED,
    PAUSE_PROGRESSION,
)


HINDI_ROMAN_MARKERS = {
    "aaj", "baazu", "dard", "dukh", "gardan", "ghutna", "ghutne", "hai", "hain",
    "kandha", "kandhe", "kalai", "kamar", "kohni", "mera", "mere", "meri", "mujhe",
    "mein", "nahi", "nahin", "ni", "pet", "raha", "rahi", "seena", "takleef",
}
LANGUAGE_CONFIDENCE_THRESHOLD = 0.65

_EXPLANATIONS = {
    "english": {
        PAUSE_PROGRESSION: "Pain was reported, so progression is paused for safety review. Your workout details are kept.",
        MORE_DATA_NEEDED: "I need complete workout information and history for this exercise before coaching.",
        MAINTAIN_CURRENT_LOAD: "There is not reliable performance feedback to justify a load change, so maintain your current load.",
        "unknown": "I cannot make a coaching decision from the available information yet.",
    },
    "hindi": {
        PAUSE_PROGRESSION: "\u0926\u0930\u094d\u0926 \u0915\u0940 \u091c\u093e\u0928\u0915\u093e\u0930\u0940 \u092e\u093f\u0932\u0940 \u0939\u0948, \u0907\u0938\u0932\u093f\u090f \u0938\u0941\u0930\u0915\u094d\u0937\u093e \u0938\u092e\u0940\u0915\u094d\u0937\u093e \u0924\u0915 \u0906\u0917\u0947 \u092c\u0922\u093c\u0928\u093e \u0930\u094b\u0915 \u0926\u093f\u092f\u093e \u0917\u092f\u093e \u0939\u0948\u0964 \u0906\u092a\u0915\u093e \u0935\u0930\u094d\u0915\u0906\u0909\u091f \u0930\u093f\u0915\u0949\u0930\u094d\u0921 \u0938\u0941\u0930\u0915\u094d\u0937\u093f\u0924 \u0939\u0948\u0964",
        MORE_DATA_NEEDED: "\u0938\u0932\u093e\u0939 \u0926\u0947\u0928\u0947 \u0938\u0947 \u092a\u0939\u0932\u0947 \u0907\u0938 \u090f\u0915\u094d\u0938\u0930\u0938\u093e\u0907\u091c\u093c \u0915\u0940 \u092a\u0942\u0930\u0940 \u091c\u093e\u0928\u0915\u093e\u0930\u0940 \u0914\u0930 \u092a\u093f\u091b\u0932\u093e \u0930\u093f\u0915\u0949\u0930\u094d\u0921 \u091a\u093e\u0939\u093f\u090f\u0964",
        MAINTAIN_CURRENT_LOAD: "\u0905\u092d\u0940 \u0935\u091c\u093c\u0928 \u092c\u0926\u0932\u0928\u0947 \u0915\u093e \u092d\u0930\u094b\u0938\u0947\u092e\u0902\u0926 \u0906\u0927\u093e\u0930 \u0928\u0939\u0940\u0902 \u0939\u0948, \u0907\u0938\u0932\u093f\u090f \u092e\u094c\u091c\u0942\u0926\u093e \u0935\u091c\u093c\u0928 \u092c\u0928\u093e\u090f \u0930\u0916\u0947\u0902\u0964",
        "unknown": "\u0905\u092d\u0940 \u0909\u092a\u0932\u092c\u094d\u0927 \u091c\u093e\u0928\u0915\u093e\u0930\u0940 \u0938\u0947 \u0915\u094b\u091a\u093f\u0902\u0917 \u0915\u093e \u092b\u0948\u0938\u0932\u093e \u0928\u0939\u0940\u0902 \u0915\u093f\u092f\u093e \u091c\u093e \u0938\u0915\u0924\u093e\u0964",
    },
    "hinglish": {
        PAUSE_PROGRESSION: "Pain \u0915\u0940 report \u092e\u093f\u0932\u0940 \u0939\u0948, isliye safety review \u0924\u0915 progression pause \u0930\u0939\u0947\u0917\u0940. \u0906\u092a\u0915\u093e workout record \u0938\u0941\u0930\u0915\u094d\u0937\u093f\u0924 \u0939\u0948.",
        MORE_DATA_NEEDED: "Coaching \u0915\u0947 \u0932\u093f\u090f is exercise \u0915\u0940 complete details aur \u0925\u094b\u0921\u093c\u093e history \u091a\u093e\u0939\u093f\u090f.",
        MAINTAIN_CURRENT_LOAD: "Weight \u092c\u0926\u0932\u0928\u0947 \u0915\u093e \u0905\u092d\u0940 reliable feedback \u0928\u0939\u0940\u0902 \u0939\u0948, isliye current load maintain \u0915\u0930\u0947\u0902.",
        "unknown": "\u0905\u092d\u0940 available information \u0938\u0947 coaching decision \u0928\u0939\u0940\u0902 \u0932\u0947 \u0938\u0915\u0924\u0947.",
    },
}


def select_coaching_language(
    language_code: str | None,
    language_probability: float | None,
    transcript: str | None,
) -> str:
    """Select wording language from reliable Saaras metadata and transcript cues."""
    text = transcript.casefold() if isinstance(transcript, str) else ""
    words = set(re.findall(r"[a-z]+", text))
    has_devanagari = re.search(r"[\u0900-\u097f]", text) is not None
    has_roman_hindi = bool(words & HINDI_ROMAN_MARKERS)

    if has_devanagari and words:
        return "hinglish"
    if has_devanagari:
        return "hindi"
    if has_roman_hindi:
        return "hinglish"

    code = language_code.casefold().replace("_", "-") if isinstance(language_code, str) else ""
    confident = (
        isinstance(language_probability, (int, float))
        and not isinstance(language_probability, bool)
        and language_probability >= LANGUAGE_CONFIDENCE_THRESHOLD
    )
    if confident and code.startswith("hi"):
        return "hinglish" if words else "hindi"
    if confident and code.startswith("en"):
        return "english"
    return "english"


_PROFILE_CONTEXT = {
    "english": {
        "goals": {
            "Strength": "For your strength goal, future load changes should follow your recorded results.",
            "Muscle building": "For muscle building, future load changes should follow your recorded results.",
            "Endurance": "For endurance, future load changes should follow your recorded results.",
            "General fitness": "For general fitness, future load changes should follow your recorded results.",
            "Flexibility": "Your flexibility goal alone does not call for a load change; recorded results still guide it.",
        },
        "experience": {
            "Beginner": "As a beginner, keep guidance grounded in the sessions you have logged.",
            "Intermediate": "At your intermediate experience level, keep guidance grounded in logged sessions.",
            "Advanced": "Even at an advanced level, keep guidance grounded in logged sessions.",
        },
    },
    "hindi": {
        "goals": {
            "Strength": "\u0906\u092a\u0915\u0947 \u0924\u093e\u0915\u0924 \u0915\u0947 \u0932\u0915\u094d\u0937\u094d\u092f \u0915\u0947 \u0932\u093f\u090f, \u0906\u0917\u0947 \u0915\u093e \u0935\u091c\u093c\u0928 \u092c\u0926\u0932\u093e\u0935 \u0906\u092a\u0915\u0947 \u0926\u0930\u094d\u091c \u0915\u093f\u090f \u0917\u090f \u0928\u0924\u0940\u091c\u094b\u0902 \u092a\u0930 \u0906\u0927\u093e\u0930\u093f\u0924 \u0939\u094b\u0917\u093e\u0964",
            "Muscle building": "\u092e\u0938\u0932 \u092c\u0928\u093e\u0928\u0947 \u0915\u0947 \u0932\u0915\u094d\u0937\u094d\u092f \u0915\u0947 \u0932\u093f\u090f, \u0906\u0917\u0947 \u0915\u093e \u0935\u091c\u093c\u0928 \u092c\u0926\u0932\u093e\u0935 \u0906\u092a\u0915\u0947 \u0926\u0930\u094d\u091c \u0915\u093f\u090f \u0917\u090f \u0928\u0924\u0940\u091c\u094b\u0902 \u092a\u0930 \u0906\u0927\u093e\u0930\u093f\u0924 \u0939\u094b\u0917\u093e\u0964",
            "Endurance": "\u090f\u0902\u0921\u094d\u092f\u094b\u0930\u0947\u0902\u0938 \u0915\u0947 \u0932\u0915\u094d\u0937\u094d\u092f \u0915\u0947 \u0932\u093f\u090f, \u0906\u0917\u0947 \u0915\u093e \u0935\u091c\u093c\u0928 \u092c\u0926\u0932\u093e\u0935 \u0906\u092a\u0915\u0947 \u0926\u0930\u094d\u091c \u0915\u093f\u090f \u0917\u090f \u0928\u0924\u0940\u091c\u094b\u0902 \u092a\u0930 \u0906\u0927\u093e\u0930\u093f\u0924 \u0939\u094b\u0917\u093e\u0964",
            "General fitness": "\u0938\u093e\u092e\u093e\u0928\u094d\u092f \u092b\u093f\u091f\u0928\u0947\u0938 \u0915\u0947 \u0932\u0915\u094d\u0937\u094d\u092f \u0915\u0947 \u0932\u093f\u090f, \u0906\u0917\u0947 \u0915\u093e \u0935\u091c\u093c\u0928 \u092c\u0926\u0932\u093e\u0935 \u0906\u092a\u0915\u0947 \u0926\u0930\u094d\u091c \u0915\u093f\u090f \u0917\u090f \u0928\u0924\u0940\u091c\u094b\u0902 \u092a\u0930 \u0906\u0927\u093e\u0930\u093f\u0924 \u0939\u094b\u0917\u093e\u0964",
            "Flexibility": "\u0932\u091a\u0940\u0932\u093e\u092a\u0928 \u0915\u093e \u0932\u0915\u094d\u0937\u094d\u092f \u0905\u092a\u0928\u0947 \u0906\u092a \u092e\u0947\u0902 \u0935\u091c\u093c\u0928 \u092c\u0926\u0932\u0928\u0947 \u0915\u093e \u0915\u093e\u0930\u0923 \u0928\u0939\u0940\u0902 \u0939\u0948; \u092c\u0926\u0932\u093e\u0935 \u0926\u0930\u094d\u091c \u0928\u0924\u0940\u091c\u094b\u0902 \u092a\u0930 \u0906\u0927\u093e\u0930\u093f\u0924 \u0939\u094b\u0917\u093e\u0964",
        },
        "experience": {
            "Beginner": "\u0936\u0941\u0930\u0941\u0906\u0924\u0940 \u0938\u094d\u0924\u0930 \u092a\u0930 \u0938\u0932\u093e\u0939 \u0906\u092a\u0915\u0947 \u0926\u0930\u094d\u091c \u0915\u093f\u090f \u0917\u090f \u0935\u0930\u094d\u0915\u0906\u0909\u091f \u092a\u0930 \u0906\u0927\u093e\u0930\u093f\u0924 \u0930\u0939\u0947\u0917\u0940\u0964",
            "Intermediate": "\u0906\u092a\u0915\u0947 \u0907\u0902\u091f\u0930\u092e\u0940\u0921\u093f\u090f\u091f \u0938\u094d\u0924\u0930 \u092a\u0930 \u092d\u0940 \u0938\u0932\u093e\u0939 \u0926\u0930\u094d\u091c \u0915\u093f\u090f \u0917\u090f \u0935\u0930\u094d\u0915\u0906\u0909\u091f \u092a\u0930 \u0906\u0927\u093e\u0930\u093f\u0924 \u0930\u0939\u0947\u0917\u0940\u0964",
            "Advanced": "\u090f\u0921\u0935\u093e\u0902\u0938 \u0938\u094d\u0924\u0930 \u092a\u0930 \u092d\u0940 \u092c\u0926\u0932\u093e\u0935 \u0915\u0947 \u0932\u093f\u090f \u0926\u0930\u094d\u091c \u0915\u093f\u090f \u0917\u090f \u0935\u0930\u094d\u0915\u0906\u0909\u091f \u0915\u093e \u0906\u0927\u093e\u0930 \u091c\u093c\u0930\u0942\u0930\u0940 \u0939\u0948\u0964",
        },
    },
    "hinglish": {
        "goals": {
            "Strength": "Strength goal ke liye, aage load change aapke recorded results ke basis par hoga.",
            "Muscle building": "Muscle building ke liye, aage load change aapke recorded results ke basis par hoga.",
            "Endurance": "Endurance goal ke liye, aage load change aapke recorded results ke basis par hoga.",
            "General fitness": "General fitness ke liye, aage load change aapke recorded results ke basis par hoga.",
            "Flexibility": "Flexibility goal se khud-ba-khud load change nahi hota; decision recorded results par rahega.",
        },
        "experience": {
            "Beginner": "Beginner level par guidance aapke logged sessions ko dekhkar hi hogi.",
            "Intermediate": "Intermediate level par bhi guidance logged sessions ke basis par rahegi.",
            "Advanced": "Advanced level par bhi change ke liye logged sessions ka support chahiye.",
        },
    },
}

def explain_coaching_decision(
    decision: dict,
    language: str = "english",
    profile: dict | None = None,
) -> str:
    """Localize an authoritative decision and optionally add profile context."""
    language_key = language.casefold() if isinstance(language, str) else "english"
    explanations = _EXPLANATIONS.get(language_key, _EXPLANATIONS["english"])
    status = decision.get("decision") if isinstance(decision, dict) else "unknown"
    explanation = explanations.get(status, explanations["unknown"])

    # Safety language remains definitive and is never softened with profile context.
    if status == PAUSE_PROGRESSION or not isinstance(profile, dict):
        return explanation

    context = _PROFILE_CONTEXT.get(language_key, _PROFILE_CONTEXT["english"])
    additions = []
    goal = profile.get("primary_goal")
    experience = profile.get("experience_level")
    if goal in context["goals"]:
        additions.append(context["goals"][goal])
    if experience in context["experience"]:
        additions.append(context["experience"][experience])
    return " ".join([explanation, *additions])
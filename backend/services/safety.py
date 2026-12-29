import re
import unicodedata

PAIN_KEYWORDS = (
    "pain", "pains", "painful", "hurt", "hurts", "hurting", "ache", "aches",
    "aching", "sore", "soreness", "cramp", "cramps", "cramping", "spasm",
    "spasms", "twinge", "injury", "injured", "sprain", "sprained", "strain",
    "strained", "swelling", "swollen", "bruise", "bruised", "uncomfortable",
    "sharp pain", "sudden pain", "shooting pain", "burning pain", "throbbing pain",
    "muscle burning", "muscle is burning",
    "discomfort", "difficulty moving", "trouble moving", "can't move", "cannot move",
    "unable to move", "can't bear weight", "cannot bear weight", "unable to bear weight",
    "difficulty bearing weight", "dard", "dukhta", "dukh", "takleef", "chot",
    "sujan", "soojan", "jod", "jodon", "\u0926\u0930\u094d\u0926",
    "\u0926\u0941\u0916", "\u0924\u0915\u0932\u0940\u092b", "\u091a\u094b\u091f",
    "\u0938\u0942\u091c\u0928", "\u0938\u0942\u091c\u093e", "\u091c\u094b\u0921\u093c",
    "\u091c\u094b\u0921\u093c\u094b\u0902", "\u0939\u093f\u0932\u093e\u0928\u0947 \u092e\u0947\u0902 \u0926\u093f\u0915\u094d\u0915\u0924",
    "\u091a\u0932\u0928\u0947 \u092e\u0947\u0902 \u0926\u093f\u0915\u094d\u0915\u0924",
    "\u0935\u091c\u0928 \u0928\u0939\u0940\u0902 \u0921\u093e\u0932 \u092a\u093e",
    "\u091a\u0932 \u0928\u0939\u0940\u0902 \u092a\u093e",
    "\u092a\u0940\u0921\u093c\u093e",
)

BODY_PARTS = {
    "shoulder": ("shoulder", "shoulders", "kandha", "kandhe", "kandhon", "\u0915\u0902\u0927\u093e", "\u0915\u0902\u0927\u0947"),
    "knee": ("knee", "knees", "ghutna", "ghutne", "ghutnon", "\u0918\u0941\u091f\u0928\u093e", "\u0918\u0941\u091f\u0928\u0947"),
    "lower back": ("lower back", "low back", "lumbar", "kamar", "\u0915\u092e\u0930"),
    "upper back": ("upper back", "upper spine"),
    "back": ("back", "peeth", "\u092a\u0940\u0920"),
    "neck": ("neck", "gardan", "\u0917\u0930\u094d\u0926\u0928"),
    "wrist": ("wrist", "kalai", "kalaai", "\u0915\u0932\u093e\u0908"),
    "elbow": ("elbow", "kohni", "kohnee", "\u0915\u094b\u0939\u0928\u0940"),
    "ankle": ("ankle", "takhna", "takhne", "\u091f\u0916\u0928\u093e"),
    "chest": ("chest", "seena", "seene", "\u0938\u0940\u0928\u093e", "\u091b\u093e\u0924\u0940"),
    "hip": ("hip", "hips", "koolha", "kulha", "\u0915\u0942\u0932\u094d\u0939\u093e"),
    "thigh": ("thigh", "jaangh", "jangh", "\u091c\u093e\u0902\u0918"),
    "calf": ("calf", "calves", "pindli", "\u092a\u093f\u0902\u0921\u0932\u0940"),
    "arm": ("arm", "arms", "baazu", "\u092c\u093e\u0902\u0939", "\u092c\u093e\u091c\u0942"),
    "hand": ("hand", "hands", "haath", "\u0939\u093e\u0925"),
    "leg": ("leg", "legs", "taang", "\u091f\u093e\u0902\u0917"),
    "foot": ("foot", "feet", "pair", "\u092a\u0948\u0930"),
    "head": ("head", "sir", "\u0938\u093f\u0930"),
    "stomach": ("stomach", "abdomen", "pet", "\u092a\u0947\u091f"),
    "muscle": ("muscle", "muscles", "manspesh", "maanspesh", "\u092e\u093e\u0902\u0938\u092a\u0947\u0936\u0940", "\u092e\u093e\u0902\u0938\u092a\u0947\u0936\u093f\u092f\u093e\u0902"),
    "joint": ("joint", "joints", "jod", "jodon", "\u091c\u094b\u0921\u093c", "\u091c\u094b\u0921\u093c\u094b\u0902"),
}

_NEG_BEFORE = (
    re.compile(r"(?:\bno|\bwithout|\bnot)\s+(?:(?:any|much)\s+)?$"),
    re.compile(r"\b(?:do|does|did)(?:n't|\s+not)\s+(?:(?:have|feel|experience)\s+)?(?:any\s+)?$"),
    re.compile(r"\b(?:am|is|are|was|were)(?:n't|\s+not)\s+(?:in\s+)?$"),
    re.compile(r"\b(?:never|rarely)\s+(?:have|feel|experience|notice)\s+(?:any\s+)?$"),
    re.compile(r"\b(?:no|without)\s+(?:(?:any|much)\s+)?(?:[\w'-]+\s+){1,3}$"),
    re.compile(r"\b(?:do|does|did)(?:n't|\s+not)\s+(?:(?:have|feel|experience|notice)\s+)?(?:[\w'-]+\s+){1,3}$"),
)
_NEG_AFTER = re.compile(
    r"^\s*(?:not|never|nahi|nahin|ni|\u0928\u0939\u0940\u0902|\u0928\u0939\u0940)(?!\w)"
    r"(?:\s+(?:hai|hain|ho|hota|hoti|tha|thi|\u0939\u0948|\u0939\u0948\u0902|\u0939\u094b|\u0925\u093e|\u0925\u0940))*"
)
_CLAUSE_BREAK = re.compile(r"\b(?:but|however|although|though)\b|[.!?;]")

_EMERGENCY_PATTERNS = {
    "chest_pain_or_pressure": (
        re.compile(
            r"(?:(?:chest|seena|seene|chhati)\b[\s\S]{0,35}\b(?:pain|pains|hurt|hurts|aching|pressure|tightness|dard|dabav|jakdan)\b"
            r"|\b(?:pain|pains|hurt|hurts|aching|pressure|tightness|dard|dabav|jakdan)\b[\s\S]{0,35}\b(?:chest|seena|seene|chhati)\b"
            r"|(?:\u0938\u0940\u0928\u0947?|\u091b\u093e\u0924\u0940)[\s\S]{0,35}(?:\u0926\u0930\u094d\u0926|\u0926\u092c\u093e\u0935|\u091c\u0915\u0921\u093c\u0928)"
            r"|(?:\u0926\u0930\u094d\u0926|\u0926\u092c\u093e\u0935)[\s\S]{0,35}(?:\u0938\u0940\u0928\u0947?|\u091b\u093e\u0924\u0940))"
        ),
    ),
    "difficulty_breathing": (
        re.compile(r"\b(?:severe\s+)?(?:difficulty|trouble|problems?)\s+breathing\b"),
        re.compile(r"\b(?:can't|cannot|unable to)\s+breathe\b|\bshortness of breath\b|\bsevere breathlessness\b"),
        re.compile(r"\bsaans\s+(?:nahi|nahin)\s+aa\s+r(?:ahi|aha)\b|\bsaans lene mein (?:bahut )?(?:dikkat|takleef)\b|\bsaans phool rahi hai\b"),
        re.compile(r"\u0938\u093e\u0901?\u0938[\s\S]{0,35}(?:\u0928\u0939\u0940\u0902 \u0906 \u0930\u0939\u0940|\u0932\u0947\u0928\u0947 \u092e\u0947\u0902 (?:\u092c\u0939\u0941\u0924 )?(?:\u0926\u093f\u0915\u094d\u0915\u0924|\u092a\u0930\u0947\u0936\u093e\u0928\u0940)|\u092b\u0942\u0932 \u0930\u0939\u0940)"),
    ),
    "fainting_or_unconsciousness": (
        re.compile(r"\b(?:faint(?:ed|ing)?|passed out|unconscious|lost consciousness|loss of consciousness|blacked out)\b"),
        re.compile(r"\b(?:behosh|hosh kho(?:na| diya)|chakkar kha kar gir)\b|\u092c\u0947\u0939\u094b\u0936|\u0939\u094b\u0936 \u0916\u094b|\u092c\u0947\u0939\u094b\u0936\u0940"),
    ),
    "stroke_like_symptoms": (
        re.compile(r"\b(?:face|facial|mouth|cheek)(?:\s+is)?\s+(?:droop(?:ing|ed)?|weakness|numbness)\b|\b(?:sudden|suddenly)\s+(?:one[- ]sided\s+)?(?:weakness|numbness)\b|\b(?:weakness|numbness)\s+on\s+(?:the\s+)?(?:left|right|one)\s+side\b|\b(?:difficulty|trouble|unable)\s+(?:speaking|talking)\b|\b(?:speech trouble|trouble speaking|slurred speech)\b|\bsudden confusion\b"),
        re.compile(r"\b(?:chehra|muh|munh)\s+(?:tedha|latak)|\b(?:ek taraf|achanak)\s+(?:kamzori|sunn)|\bbol(?:ne| nahi bol) mein (?:achanak )?(?:dikkat|takleef)|\bbol nahi paa(?: raha| rahi)?\b|\u091a\u0947\u0939\u0930\u093e[\s\S]{0,20}(?:\u091f\u0947\u0922\u093c\u093e|\u0932\u091f\u0915)|\u090f\u0915 \u0924\u0930\u092b[\s\S]{0,25}\u0915\u092e\u091c\u094b\u0930\u0940|\u092c\u094b\u0932\u0928\u0947 \u092e\u0947\u0902 \u0926\u093f\u0915\u094d\u0915\u0924|\u0905\u091a\u093e\u0928\u0915 \u0915\u092e\u091c\u094b\u0930\u0940"),
    ),
    "severe_bleeding": (
        re.compile(r"\b(?:severe|heavy|uncontrolled|profuse) bleeding\b|\bbleeding (?:won't|will not|doesn't) stop\b|\b(?:gushing|spurting) blood\b|\bcan't stop bleeding\b"),
        re.compile(r"\b(?:bahut|zyada|zyaada) khoon beh|\bkhoon (?:ruk nahi|band nahi)|\u092c\u0939\u0941\u0924 \u0916\u0942\u0928 \u092c\u0939|\u091c\u094d\u092f\u093e\u0926\u093e \u0916\u0942\u0928|\u0916\u0942\u0928 (?:\u0930\u0941\u0915 \u0928\u0939\u0940\u0902|\u092c\u0902\u0926 \u0928\u0939\u0940\u0902)"),
    ),
    "severe_allergic_reaction": (
        re.compile(r"\b(?:severe|serious) allergic reaction\b|\banaphylaxis\b|\b(?:throat|tongue|lips?|face)(?:\s+(?:is|are))?\s+(?:swelling|swollen)\b"),
        re.compile(r"\b(?:gala|zabaan|honth|chehra) (?:sooj|suj)"),
    ),
    "seizure_or_choking": (
        re.compile(r"\b(?:seizure|convulsion|choking|choking on)\b"),
        re.compile(r"\b(?:daura pad|gala atak|dam ghut)\b|\u0926\u094c\u0930\u093e \u092a\u0921\u093c|\u0917\u0932\u093e \u0905\u091f\u0915|\u0926\u092e \u0918\u0941\u091f"),
    ),
}

_ROMAN_HINDI_MARKERS = {
    "aaj", "baazu", "dard", "dukh", "gardan", "ghutna", "ghutne", "hai", "hain",
    "kandha", "kandhe", "kalai", "kamar", "kohni", "mera", "mere", "meri", "mujhe",
    "mein", "nahi", "nahin", "ni", "pet", "raha", "rahi", "saans", "seene", "takleef",
}

_GUIDANCE = {
    "english": {
        "pain": "Pain or injury symptoms were reported. Stop the exercise causing them; do not push through pain. Aro has paused workout progression. Seek medical assessment if symptoms are severe, persistent, worsening, or recurring.",
        "emergency": "Possible emergency symptoms were reported. Stop exercising and seek immediate emergency assistance now. In India, call 112. Aro cannot diagnose emergencies.",
    },
    "hindi": {
        "pain": "\u0926\u0930\u094d\u0926 \u092f\u093e \u091a\u094b\u091f \u0915\u0947 \u0932\u0915\u094d\u0937\u0923 \u092c\u0924\u093e\u090f \u0917\u090f \u0939\u0948\u0902\u0964 \u091c\u093f\u0938 \u0935\u094d\u092f\u093e\u092f\u093e\u092e \u0938\u0947 \u0926\u0930\u094d\u0926 \u0939\u094b \u0930\u0939\u093e \u0939\u0948 \u0909\u0938\u0947 \u0930\u094b\u0915\u0947\u0902 \u0914\u0930 \u0926\u0930\u094d\u0926 \u0938\u0939\u0915\u0930 \u091c\u093e\u0930\u0940 \u0928 \u0930\u0916\u0947\u0902\u0964 Aro \u0928\u0947 \u0906\u0917\u0947 \u0915\u0940 \u092a\u094d\u0930\u0917\u0924\u093f \u0930\u094b\u0915 \u0926\u0940 \u0939\u0948\u0964 \u0932\u0915\u094d\u0937\u0923 \u0917\u0902\u092d\u0940\u0930, \u0932\u0917\u093e\u0924\u093e\u0930, \u092c\u0922\u093c\u0924\u0947 \u0939\u0941\u090f \u092f\u093e \u092c\u093e\u0930-\u092c\u093e\u0930 \u0939\u094b\u0902 \u0924\u094b \u091a\u093f\u0915\u093f\u0924\u094d\u0938\u093e \u091c\u093e\u0902\u091a \u0932\u0947\u0902\u0964",
        "emergency": "\u0906\u092a\u093e\u0924\u0915\u093e\u0932\u0940\u0928 \u0932\u0915\u094d\u0937\u0923 \u0939\u094b \u0938\u0915\u0924\u0947 \u0939\u0948\u0902\u0964 \u0905\u092d\u0940 \u0935\u094d\u092f\u093e\u092f\u093e\u092e \u0930\u094b\u0915\u0947\u0902 \u0914\u0930 \u0924\u0941\u0930\u0902\u0924 \u0906\u092a\u093e\u0924\u0915\u093e\u0932\u0940\u0928 \u0938\u0939\u093e\u092f\u0924\u093e \u0932\u0947\u0902\u0964 \u092d\u093e\u0930\u0924 \u092e\u0947\u0902 112 \u092a\u0930 \u0915\u0949\u0932 \u0915\u0930\u0947\u0902\u0964 Aro \u0906\u092a\u093e\u0924 \u0938\u094d\u0925\u093f\u0924\u093f \u0915\u093e \u0928\u093f\u0926\u093e\u0928 \u0928\u0939\u0940\u0902 \u0915\u0930 \u0938\u0915\u0924\u093e\u0964",
    },
    "hinglish": {
        "pain": "Pain ya injury symptoms report hue hain. Jis exercise se pain ho raha hai use rok dein; pain ko push through na karein. Aro ne workout progression pause kar di hai. Symptoms severe, persistent, worsening, ya baar-baar hon to medical assessment lein.",
        "emergency": "Possible emergency symptoms report hue hain. Abhi exercise rok dein aur turant emergency help lein. India mein 112 par call karein. Aro emergency diagnose nahi kar sakta.",
    },
}


def _pattern(phrase: str) -> re.Pattern:
    phrase = re.escape(phrase.casefold()).replace(r"\ ", r"[\s-]+")
    return re.compile(rf"(?<!\w){phrase}(?!\w)")


def _negated(text: str, start: int, end: int) -> bool:
    prefix = text[max(0, start - 80):start]
    return (any(pattern.search(prefix) for pattern in _NEG_BEFORE)
            or _NEG_AFTER.match(text[end:end + 48]) is not None)


def _body_parts(text: str, pain_mentions: list[tuple[int, int, bool]]) -> list[str]:
    bounds = [0]
    for match in _CLAUSE_BREAK.finditer(text):
        bounds.extend((match.start(), match.end()))
    bounds.append(len(text))
    found = []
    for i in range(0, len(bounds) - 1, 2):
        start, end = bounds[i], bounds[i + 1]
        mentions = [p for p in pain_mentions if start <= p[0] and p[1] <= end]
        if not mentions:
            continue
        matches = []
        for part, aliases in BODY_PARTS.items():
            for alias in aliases:
                matches.extend((start + m.start(), start + m.end(), part)
                               for m in _pattern(alias).finditer(text[start:end]))
        matches.sort(key=lambda item: (item[0], -(item[1] - item[0])))
        accepted = []
        for left, right, part in matches:
            if any(left < r and right > l for l, r, _ in accepted):
                continue
            near = min(mentions, key=lambda p: max(0, p[0] - right, left - p[1]))
            distance = max(0, near[0] - right, left - near[1])
            if near[2] and distance <= 60:
                accepted.append((left, right, part))
        found.extend(accepted)
    result = []
    for _, _, part in sorted(found):
        if part not in result:
            result.append(part)
    return result


def _detect_pain_details(transcript: str) -> dict:
    """Detect non-negated pain and functional limitation language."""
    empty = {
        "pain_detected": False,
        "detected_keywords": [],
        "body_parts": [],
        "requires_safety_review": False,
    }
    if not isinstance(transcript, str) or not transcript.strip():
        return empty
    text = unicodedata.normalize("NFC", transcript).casefold()
    keywords, mentions = [], []
    for keyword in PAIN_KEYWORDS:
        active = False
        for match in _pattern(keyword).finditer(text):
            negated = _negated(text, match.start(), match.end())
            mentions.append((match.start(), match.end(), not negated))
            active |= not negated
        if active:
            keywords.append(keyword)
    detected = bool(keywords)
    return {
        "pain_detected": detected,
        "detected_keywords": keywords,
        "body_parts": _body_parts(text, mentions) if detected else [],
        "requires_safety_review": detected,
    }


def detect_pain(transcript: str) -> dict:
    """Backward-compatible pain-only result for existing callers."""
    return _detect_pain_details(transcript)


def _detect_emergencies(text: str) -> list[str]:
    detected = []
    for category, patterns in _EMERGENCY_PATTERNS.items():
        if any(
            not _negated(text, match.start(), match.end())
            for pattern in patterns
            for match in pattern.finditer(text)
        ):
            detected.append(category)
    return detected


def assess_safety(transcript: str) -> dict:
    """Detect pain and potential emergency signals without making a diagnosis."""
    pain = _detect_pain_details(transcript)
    if not isinstance(transcript, str) or not transcript.strip():
        text = ""
    else:
        text = unicodedata.normalize("NFC", transcript).casefold()
    emergencies = _detect_emergencies(text)
    return {
        **pain,
        "emergency_detected": bool(emergencies),
        "emergency_keywords": emergencies,
        "requires_safety_review": pain["pain_detected"] or bool(emergencies),
    }


def _safety_language(
    transcript: str | None,
    language_code: str | None = None,
) -> str:
    text = transcript if isinstance(transcript, str) else ""
    words = set(re.findall(r"[a-z]+", text.casefold()))
    has_devanagari = re.search(r"[\u0900-\u097f]", text) is not None
    if words & _ROMAN_HINDI_MARKERS:
        return "hinglish"
    if has_devanagari:
        return "hinglish" if words else "hindi"
    if isinstance(language_code, str) and language_code.casefold().startswith("hi"):
        return "hindi"
    return "english"


def safety_guidance(
    safety_result: dict,
    transcript: str | None = None,
    language_code: str | None = None,
) -> str | None:
    """Return cautious, localized next steps for detected safety concerns."""
    if not isinstance(safety_result, dict):
        return None
    level = (
        "emergency"
        if safety_result.get("emergency_detected") is True
        else "pain"
        if safety_result.get("requires_safety_review") is True
        else None
    )
    if level is None:
        return None
    language = _safety_language(transcript, language_code)
    return _GUIDANCE[language][level]

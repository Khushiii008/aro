import re
import unicodedata

PAIN_KEYWORDS = (
    "pain", "painful", "hurt", "hurts", "hurting", "ache", "aches", "aching",
    "sore", "soreness", "injury", "injured", "uncomfortable", "discomfort",
    "dard", "dukh", "takleef", "chot", "\u0926\u0930\u094d\u0926",
    "\u0926\u0941\u0916", "\u0924\u0915\u0932\u0940\u092b", "\u091a\u094b\u091f",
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
}

_NEG_BEFORE = (
    re.compile(r"(?:\bno|\bwithout|\bnot)\s+(?:(?:any|much)\s+)?$"),
    re.compile(r"\b(?:do|does|did)(?:n't|\s+not)\s+(?:(?:have|feel|experience)\s+)?(?:any\s+)?$"),
    re.compile(r"\b(?:am|is|are|was|were)(?:n't|\s+not)\s+(?:in\s+)?$"),
)
_NEG_AFTER = re.compile(
    r"^\s*(?:not|never|nahi|nahin|ni|\u0928\u0939\u0940\u0902|\u0928\u0939\u0940)(?!\w)"
    r"(?:\s+(?:hai|hain|ho|hota|hoti|tha|thi|\u0939\u0948|\u0939\u0948\u0902|\u0939\u094b|\u0925\u093e|\u0925\u0940))*"
)
_CLAUSE_BREAK = re.compile(r"\b(?:but|however|although|though)\b|[.!?;]")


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


def detect_pain(transcript: str) -> dict:
    """Detect non-negated pain reports and normalize affected body parts."""
    empty = {"pain_detected": False, "detected_keywords": [], "body_parts": [],
             "requires_safety_review": False}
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
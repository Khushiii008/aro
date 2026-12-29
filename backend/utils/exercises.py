"""Deterministic exercise-name normalization shared across Aro."""

import unicodedata


_IRREGULAR_PLURALS = {
    "ups": "up",
}
_INVARIANT_FINAL_WORDS = {"series"}


def _singularize_final_word(word: str) -> str:
    """Normalize a common English plural ending on the final name token."""
    if word in _INVARIANT_FINAL_WORDS:
        return word
    if word in _IRREGULAR_PLURALS:
        return _IRREGULAR_PLURALS[word]
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith(("sses", "shes", "ches", "xes", "zes")):
        return word[:-2]
    if (
        len(word) > 3
        and word.endswith("s")
        and not word.endswith(("ss", "us", "is", "ics"))
    ):
        return word[:-1]
    return word


def normalize_exercise_name(name: object) -> str:
    """Return a stable title-cased display name for an exercise.

    Case and punctuation differences are treated as separators. Only the final
    token is singularized, keeping modifiers such as "jump" and "incline" intact.
    This works for unseen names without a fixed exercise catalogue.
    """
    if not isinstance(name, str):
        return ""

    folded = unicodedata.normalize("NFKC", name).casefold()
    words = []
    current = []
    for character in folded:
        if unicodedata.category(character)[0] in ("L", "N"):
            current.append(character)
        elif current:
            words.append("".join(current))
            current = []
    if current:
        words.append("".join(current))
    if not words:
        return ""

    words[-1] = _singularize_final_word(words[-1])
    return " ".join(word[0].upper() + word[1:] for word in words)


def exercise_key(name: object) -> str:
    """Return the comparison key used for equivalent exercise names."""
    return normalize_exercise_name(name).casefold()

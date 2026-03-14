import re
from typing import Literal

Intent = Literal[
    "memory_write",
    "memory_query",
    "open_loop_create",
    "open_loop_query",
    "open_loop_close",
    "date_query",
    "time_query",
    "weekday_query",
    "help_query",
    "general_chat",
]

QUESTION_PREFIXES = re.compile(r"^(what|when|where|who|how|do i|did i|am i)\b", re.IGNORECASE)
PREFERENCE_PREFIXES = re.compile(r"^i (like|enjoy|love|prefer)\b", re.IGNORECASE)
HEBREW_PREFERENCE_PREFIXES = re.compile(r"^אני אוהב(?:ת)?\b")
HEBREW_MEMORY_QUERY_PREFIXES = re.compile(r"^(האם|מה)\s", re.IGNORECASE)
ENGLISH_OPEN_LOOP_COMMITMENT_PREFIXES = re.compile(r"^(i need to|need to)\b", re.IGNORECASE)
HEBREW_OPEN_LOOP_COMMITMENT_PREFIXES = re.compile(r"^צריך(?:ה)?\s")
HEBREW_OPEN_LOOP_COMMITMENT_PREFIXES_MOJIBAKE = re.compile(r"^×¦×¨×™×š(?:×”)?\s")


def classify_intent(message: str) -> Intent:
    normalized = message.strip()
    lowered = normalized.lower()

    if "מה התאריך היום" in normalized or (("date" in lowered and "today" in lowered) and "tomorrow" not in lowered):
        return "date_query"
    if "מה השעה" in lowered or "what time" in lowered:
        return "time_query"
    if "איזה יום" in lowered or "what day" in lowered:
        return "weekday_query"
    if "מה אתה יודע לעשות" in lowered or "what can you do" in lowered:
        return "help_query"

    if (
        "מה פתוח" in normalized
        or "×ž×” ×¤×ª×•×—" in normalized
        or "על מה אני צריך לעשות follow-up" in normalized
        or "what is open" in lowered
        or "open loops" in lowered
    ):
        return "open_loop_query"

    if (
        normalized.startswith("סיימתי")
        or normalized.startswith("חזרתי")
        or normalized.startswith("בוצע")
        or lowered.startswith("i finished")
        or lowered.startswith("i'm done")
    ):
        return "open_loop_close"

    if (
        normalized.startswith("תזכיר לי")
        or "remind me" in lowered
        or ENGLISH_OPEN_LOOP_COMMITMENT_PREFIXES.search(normalized)
        or HEBREW_OPEN_LOOP_COMMITMENT_PREFIXES.search(normalized)
        or HEBREW_OPEN_LOOP_COMMITMENT_PREFIXES_MOJIBAKE.search(normalized)
    ):
        return "open_loop_create"

    if PREFERENCE_PREFIXES.search(normalized) or HEBREW_PREFERENCE_PREFIXES.search(normalized):
        return "memory_write"

    if HEBREW_MEMORY_QUERY_PREFIXES.search(normalized) or QUESTION_PREFIXES.search(lowered):
        return "memory_query"

    if "?" in normalized and len(normalized) > 10:
        return "memory_query"

    return "general_chat"

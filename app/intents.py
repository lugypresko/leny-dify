import re
from typing import Literal

Intent = Literal[
    "memory_write",
    "memory_query",
    "open_loop_create",
    "open_loop_update",
    "open_loop_query",
    "open_loop_close",
    "weather_query",
    "date_query",
    "time_query",
    "weekday_query",
    "help_query",
    "general_chat",
]

QUESTION_PREFIXES = re.compile(r"^(what|when|where|who|how|do i|did i|am i)\b", re.IGNORECASE)
PREFERENCE_PREFIXES = re.compile(r"^i (like|enjoy|love|prefer)\b", re.IGNORECASE)
REMEMBER_PREFERENCE_PREFIXES = re.compile(r"^remember that\s+.+\s+(prefers|likes|hates)\b", re.IGNORECASE)
ENGLISH_OPEN_LOOP_COMMITMENT_PREFIXES = re.compile(r"^(i need to|need to)\b", re.IGNORECASE)

HE_WHAT_TIME = "\u05de\u05d4 \u05d4\u05e9\u05e2\u05d4"
HE_WHAT_DAY = "\u05d0\u05d9\u05d6\u05d4 \u05d9\u05d5\u05dd"
HE_WHAT_CAN_YOU_DO = "\u05de\u05d4 \u05d0\u05ea\u05d4 \u05d9\u05d5\u05d3\u05e2 \u05dc\u05e2\u05e9\u05d5\u05ea"
HE_WHAT_OPEN = "\u05de\u05d4 \u05e4\u05ea\u05d5\u05d7"
HE_ABOUT_WHAT = "\u05e2\u05dc \u05de\u05d4"
HE_DONE_1 = "\u05e1\u05d9\u05d9\u05de\u05ea\u05d9"
HE_DONE_2 = "\u05d7\u05d6\u05e8\u05ea\u05d9"
HE_DONE_3 = "\u05d1\u05d5\u05e6\u05e2"
HE_DONE_4 = "\u05d3\u05d9\u05d1\u05e8\u05ea\u05d9 \u05e2\u05dd"
HE_DONE_5 = "\u05e0\u05e4\u05d2\u05e9\u05ea\u05d9 \u05e2\u05dd"
HE_DONE_6 = "\u05e0\u05e4\u05d2\u05e9\u05e0\u05d5"
HE_CLOSED = "\u05e1\u05d2\u05d5\u05e8"
HE_REMIND_ME = "\u05ea\u05d6\u05db\u05d9\u05e8 \u05dc\u05d9"
HE_SCHEDULE_MEETING = "\u05ea\u05e7\u05d1\u05e2 \u05dc\u05d9 \u05e4\u05d2\u05d9\u05e9\u05d4"
HE_MOVE_REMINDER = "\u05ea\u05d6\u05d9\u05d6 \u05d0\u05ea \u05d4\u05ea\u05d6\u05db\u05d5\u05e8\u05ea"
HE_WEATHER = "\u05de\u05d6\u05d2 \u05d4\u05d0\u05d5\u05d5\u05d9\u05e8"
HE_NEED = "\u05e6\u05e8\u05d9\u05da"
HE_NEED_F = "\u05e6\u05e8\u05d9\u05db\u05d4"
HE_I_LOVE = "\u05d0\u05e0\u05d9 \u05d0\u05d5\u05d4\u05d1"
HE_I_LOVE_F = "\u05d0\u05e0\u05d9 \u05d0\u05d5\u05d4\u05d1\u05ea"
HE_I_PREFER = "\u05d0\u05e0\u05d9 \u05de\u05e2\u05d3\u05d9\u05e3"
HE_I_PREFER_F = "\u05d0\u05e0\u05d9 \u05de\u05e2\u05d3\u05d9\u05e4\u05d4"
HE_DO_I = "\u05d4\u05d0\u05dd"
HE_WHAT = "\u05de\u05d4"
MOJIBAKE_I_LOVE = "×× ×™ ××•×”×‘"
MOJIBAKE_REMIND_ME = "×ª×–×›×™×¨ ×œ×™"
MOJIBAKE_WHAT_OPEN = "×ž×” ×¤×ª×•×—"
MOJIBAKE_ABOUT_WHAT = "×¢×œ ×ž×”"
MOJIBAKE_NEED = "×¦×¨×™×š"
MOJIBAKE_NEED_F = "×¦×¨×™×›×”"
DOUBLE_MOJIBAKE_NEED = "Ã—Â¦Ã—Â¨Ã—â„¢Ã—Å¡"

MISSION_HINTS = (
    "\u05d0\u05e1\u05d8\u05e8\u05d8\u05d2\u05d9\u05ea",
    "\u05d0\u05e1\u05d8\u05e8\u05d8\u05d2\u05d9\u05d4",
    "\u05ea\u05db\u05e0\u05d9\u05ea",
    "\u05ea\u05d5\u05db\u05e0\u05d9\u05ea",
    "strategy",
    "plan",
    "roadmap",
    "marketing",
    "\u05e9\u05d9\u05d5\u05d5\u05e7",
)
SIMPLE_CHITCHAT = {"hello", "hi", "hey", "yo", "\u05d4\u05d9\u05d9", "\u05e9\u05dc\u05d5\u05dd"}
MISSION_REQUEST_PREFIXES = (
    re.compile(r"^(?:\u05ea\u05db\u05d9\u05df|\u05ea\u05d1\u05e0\u05d4|\u05ea\u05e2\u05e9\u05d4|\u05ea\u05ea\u05d9\u05df|\u05ea\u05e0\u05e1\u05d7|\u05ea\u05db\u05ea\u05d5\u05d1)\s+\u05dc\u05d9\b"),
    re.compile(r"^(?:help me|build me|make me|create a|draft a|write a|prepare a)\b", re.IGNORECASE),
)


def is_mission_candidate(message: str) -> bool:
    normalized = " ".join(message.strip().split()).lower()
    if not normalized or normalized in SIMPLE_CHITCHAT:
        return False
    if normalized.startswith(("what ", "when ", "where ", "who ", "how ")):
        return False
    if not any(pattern.search(normalized) for pattern in MISSION_REQUEST_PREFIXES):
        return False
    return any(hint in normalized for hint in MISSION_HINTS)


def classify_intent(message: str) -> Intent:
    normalized = message.strip()
    lowered = normalized.lower()

    if "\u05de\u05d4 \u05d4\u05ea\u05d0\u05e8\u05d9\u05da \u05d4\u05d9\u05d5\u05dd" in normalized or (("date" in lowered and "today" in lowered) and "tomorrow" not in lowered):
        return "date_query"
    if HE_WHAT_TIME in normalized or "what time" in lowered:
        return "time_query"
    if HE_WEATHER in normalized or "weather" in lowered:
        return "weather_query"
    if HE_WHAT_DAY in normalized or "what day" in lowered:
        return "weekday_query"
    if HE_WHAT_CAN_YOU_DO in normalized or "what can you do" in lowered:
        return "help_query"

    if (
        HE_WHAT_OPEN in normalized
        or MOJIBAKE_WHAT_OPEN in normalized
        or "follow-up" in lowered and HE_ABOUT_WHAT in normalized
        or "follow-up" in lowered and MOJIBAKE_ABOUT_WHAT in normalized
        or "what is open" in lowered
        or "open loops" in lowered
    ):
        return "open_loop_query"

    if (
        normalized.startswith(HE_DONE_1)
        or normalized.startswith(HE_DONE_2)
        or normalized.startswith(HE_DONE_3)
        or normalized.startswith(HE_DONE_4)
        or normalized.startswith(HE_DONE_5)
        or normalized.startswith(HE_DONE_6)
        or HE_CLOSED in normalized
        or lowered.startswith("i finished")
        or lowered.startswith("i'm done")
        or normalized.startswith("\u00d7\u00a1\u00d7\u2122\u00d7\u2122\u00d7\u009e\u00d7\u00aa\u00d7\u2122")
        or normalized.startswith("\u00d7\u201d\u00d7\u201c\u00d7\u00a8\u00d7\u00aa\u00d7\u2122")
        or normalized.startswith("\u00d7\u2018\u00d7\u2022\u00d7\u00a6\u00d7\u00a2")
    ):
        return "open_loop_close"

    if normalized.startswith(HE_MOVE_REMINDER) or lowered.startswith("move the reminder"):
        return "open_loop_update"

    if (
        normalized.startswith(HE_REMIND_ME)
        or normalized.startswith(HE_SCHEDULE_MEETING)
        or normalized.startswith(MOJIBAKE_REMIND_ME)
        or HE_REMIND_ME.split(" ")[0] in normalized
        or "remind me" in lowered
        or ENGLISH_OPEN_LOOP_COMMITMENT_PREFIXES.search(normalized)
        or normalized.startswith(HE_NEED)
        or normalized.startswith(HE_NEED_F)
        or normalized.startswith(MOJIBAKE_NEED)
        or normalized.startswith(MOJIBAKE_NEED_F)
        or normalized.startswith(DOUBLE_MOJIBAKE_NEED)
    ):
        return "open_loop_create"

    if (
        PREFERENCE_PREFIXES.search(normalized)
        or REMEMBER_PREFERENCE_PREFIXES.search(normalized)
        or normalized.startswith(HE_I_LOVE)
        or normalized.startswith(HE_I_LOVE_F)
        or normalized.startswith(HE_I_PREFER)
        or normalized.startswith(HE_I_PREFER_F)
        or normalized.startswith(MOJIBAKE_I_LOVE)
    ):
        return "memory_write"

    if (
        normalized.startswith(HE_DO_I)
        or normalized.startswith(HE_WHAT)
        or QUESTION_PREFIXES.search(lowered)
        or normalized.startswith("\u00d7\u201d\u00d7\u0090\u00d7\u009d")
        or normalized.startswith("\u00d7\u009e\u00d7\u0094")
    ):
        return "memory_query"

    if "?" in normalized and len(normalized) > 10:
        return "memory_query"

    return "general_chat"

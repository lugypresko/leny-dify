import re

from sqlalchemy.orm import Session

from app.db import Fact, FactRecord, find_fact_answer


PREFERENCE_STATEMENT = re.compile(r"^i (like|enjoy|love|prefer)\s+(.+)$", re.IGNORECASE)
REMEMBER_PREFERENCE_STATEMENT = re.compile(r"^remember that\s+(.+)$", re.IGNORECASE)
PREFERENCE_QUERY = re.compile(r"^do i like\s+(.+?)\??$", re.IGNORECASE)
HEBREW_PREFERENCE_QUERY = re.compile(r"^\u05d4\u05d0\u05dd \u05d0\u05e0\u05d9 \u05d0\u05d5\u05d4\u05d1(?:\u05ea)?\s+(.+?)\??$")
HEBREW_DRINK_QUERY = re.compile(r"^\u05de\u05d4 \u05d0\u05e0\u05d9 \u05d0\u05d5\u05d4\u05d1(?:\u05ea)? \u05dc\u05e9\u05ea\u05d5\u05ea\??$")
PREFERRED_NAME_PATTERNS = (
    re.compile(r"^(?:call me|you can call me|refer to me as)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(?:my name is|i am|i'm)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(?:\u05ea\u05e7\u05e8\u05d0 \u05dc\u05d9|\u05ea\u05e7\u05e8\u05d0\u05d9 \u05dc\u05d9|\u05e7\u05d5\u05e8\u05d0\u05d9\u05dd \u05dc\u05d9)\s+(.+)$"),
)
GREETING_PATTERNS = (
    re.compile(r"^(?:hi|hello|hey)(?:\s+lenny)?[!.?]*$", re.IGNORECASE),
    re.compile(r"^(?:\u05d4\u05d9\u05d9|\u05e9\u05dc\u05d5\u05dd)(?:\s+\u05dc\u05e0\u05d9)?[!.?]*$"),
)

HE_I_LOVE = "\u05d0\u05e0\u05d9 \u05d0\u05d5\u05d4\u05d1 "
HE_I_LOVE_F = "\u05d0\u05e0\u05d9 \u05d0\u05d5\u05d4\u05d1\u05ea "
HE_I_PREFER = "\u05d0\u05e0\u05d9 \u05de\u05e2\u05d3\u05d9\u05e3 "
HE_I_PREFER_F = "\u05d0\u05e0\u05d9 \u05de\u05e2\u05d3\u05d9\u05e4\u05d4 "


def extract_preference_fact(message: str) -> tuple[str, str] | None:
    stripped = message.strip()
    match = PREFERENCE_STATEMENT.match(stripped)
    if match:
        return ("likes", match.group(2).strip())

    remember_match = REMEMBER_PREFERENCE_STATEMENT.match(stripped)
    if remember_match:
        return ("likes", remember_match.group(1).strip())

    if stripped.startswith(HE_I_LOVE):
        return ("likes", stripped[len(HE_I_LOVE) :].strip())
    if stripped.startswith(HE_I_LOVE_F):
        return ("likes", stripped[len(HE_I_LOVE_F) :].strip())
    if stripped.startswith(HE_I_PREFER):
        return ("likes", stripped[len(HE_I_PREFER) :].strip())
    if stripped.startswith(HE_I_PREFER_F):
        return ("likes", stripped[len(HE_I_PREFER_F) :].strip())
    if stripped.startswith("\u00d7\u201a\u00d7\u00a0\u00d7\u2122 \u00d7\u201a\u00d7\u2022\u00d7\u201d\u00d7\u2018 "):
        return ("likes", stripped.split(" ", 2)[2].strip())
    if stripped.startswith("\u00d7\u201a\u00d7\u00a0\u00d7\u2122 \u00d7\u201a\u00d7\u2022\u00d7\u201d\u00d7\u2018\u00d7\u00aa "):
        return ("likes", stripped.split(" ", 2)[2].strip())

    return None


def extract_preference_query_subject(message: str) -> str | None:
    match = PREFERENCE_QUERY.match(message.strip())
    if match:
        return match.group(1).strip().rstrip("?")

    hebrew_match = HEBREW_PREFERENCE_QUERY.match(message.strip())
    if hebrew_match:
        return hebrew_match.group(1).strip().rstrip("?")

    return None


def is_greeting(message: str) -> bool:
    stripped = message.strip()
    return any(pattern.match(stripped) for pattern in GREETING_PATTERNS)


def extract_preferred_name(message: str) -> str | None:
    stripped = message.strip().strip(".!?")
    for pattern in PREFERRED_NAME_PATTERNS:
        match = pattern.match(stripped)
        if match:
            return match.group(1).strip()

    if 0 < len(stripped.split()) <= 3 and "?" not in stripped:
        return stripped

    return None


def find_preferred_name(session: Session, user_id: str) -> str | None:
    return find_fact_answer(session, user_id, "preferred_name")


def is_drink_query(message: str) -> bool:
    lowered = message.lower()
    return "drink" in lowered or bool(HEBREW_DRINK_QUERY.match(message.strip()))


def preference_matches(stored_value: str, query_subject: str) -> bool:
    stored = stored_value.strip().lower()
    query = query_subject.strip().lower()
    return stored == query or query in stored or stored in query


def resolve_fact_answer(message: str, facts: list[FactRecord]) -> str | None:
    lowered = message.lower()
    preference_subject = extract_preference_query_subject(message)

    if "drink" not in lowered and "like" not in lowered:
        if extract_preference_query_subject(message) is None and not is_drink_query(message):
            return None

    if preference_subject:
        for fact in facts:
            if fact["predicate"] == "likes" and preference_matches(fact["value"], preference_subject):
                if HEBREW_PREFERENCE_QUERY.match(message.strip()):
                    return f"\u05db\u05df, \u05d0\u05ea\u05d4 \u05d0\u05d5\u05d4\u05d1 {preference_subject}."
                return f"Yes, you like {fact['value']}."

    for fact in facts:
        if fact["predicate"] == "likes_drink" and is_drink_query(message):
            return fact["value"]

    return None


def resolve_fact_answer_from_db(session: Session, user_id: str, message: str) -> str | None:
    lowered = message.lower()
    preference_subject = extract_preference_query_subject(message)

    if preference_subject:
        rows = session.query(Fact).filter(Fact.user_id == user_id, Fact.predicate == "likes").order_by(Fact.id.desc()).all()
        for row in rows:
            if preference_matches(row.value, preference_subject):
                if HEBREW_PREFERENCE_QUERY.match(message.strip()):
                    return f"\u05db\u05df, \u05d0\u05ea\u05d4 \u05d0\u05d5\u05d4\u05d1 {preference_subject}."
                return f"Yes, you like {row.value}."

    if is_drink_query(message) or "like" in lowered:
        return find_fact_answer(session, user_id, "likes_drink")

    return None

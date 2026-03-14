import re

from sqlalchemy.orm import Session

from app.db import Fact, FactRecord, find_fact_answer


PREFERENCE_STATEMENT = re.compile(r"^i (like|enjoy|love|prefer)\s+(.+)$", re.IGNORECASE)
PREFERENCE_QUERY = re.compile(r"^do i like\s+(.+?)\??$", re.IGNORECASE)
HEBREW_PREFERENCE_STATEMENT = re.compile(r"^אני אוהב(?:ת)?\s+(.+)$")
HEBREW_PREFERENCE_QUERY = re.compile(r"^האם אני אוהב(?:ת)?\s+(.+?)\??$")
HEBREW_DRINK_QUERY = re.compile(r"^מה אני אוהב(?:ת)? לשתות\??$")


def extract_preference_fact(message: str) -> tuple[str, str] | None:
    match = PREFERENCE_STATEMENT.match(message.strip())
    if not match:
        hebrew_match = HEBREW_PREFERENCE_STATEMENT.match(message.strip())
        if not hebrew_match:
            return None
        return ("likes", hebrew_match.group(1).strip())
    return ("likes", match.group(2).strip())


def extract_preference_query_subject(message: str) -> str | None:
    match = PREFERENCE_QUERY.match(message.strip())
    if not match:
        hebrew_match = HEBREW_PREFERENCE_QUERY.match(message.strip())
        if not hebrew_match:
            return None
        return hebrew_match.group(1).strip().rstrip("?")
    return match.group(1).strip().rstrip("?")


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
                    return f"כן, אתה אוהב {preference_subject}."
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
                    return f"כן, אתה אוהב {preference_subject}."
                return f"Yes, you like {row.value}."

    if is_drink_query(message) or "like" in lowered:
        return find_fact_answer(session, user_id, "likes_drink")

    return None

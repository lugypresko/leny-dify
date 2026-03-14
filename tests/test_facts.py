from app.db import build_fact_record, create_all, create_session, insert_fact
from app.facts import (
    extract_preference_fact,
    resolve_fact_answer,
    resolve_fact_answer_from_db,
)


def test_resolve_fact_answer_returns_matching_value() -> None:
    facts = [
        build_fact_record(
            user_id="user-1",
            subject="user",
            predicate="likes_drink",
            value="coffee",
        )
    ]

    assert resolve_fact_answer("What do I like to drink?", facts) == "coffee"


def test_resolve_fact_answer_returns_none_for_unknown() -> None:
    assert resolve_fact_answer("Do I like sushi?", []) is None


def test_extract_preference_fact_for_enjoy_statement() -> None:
    assert extract_preference_fact("I enjoy biking") == ("likes", "biking")


def test_extract_preference_fact_for_love_statement() -> None:
    assert extract_preference_fact("I love sushi") == ("likes", "sushi")


def test_extract_preference_fact_for_hebrew_preference_statement() -> None:
    assert extract_preference_fact("אני אוהב לרכוב על אופניים") == ("likes", "לרכוב על אופניים")


def test_resolve_fact_answer_returns_yes_for_matching_preference() -> None:
    facts = [
        build_fact_record(
            user_id="user-1",
            subject="user",
            predicate="likes",
            value="biking",
        )
    ]

    assert resolve_fact_answer("Do I like biking?", facts) == "Yes, you like biking."


def test_resolve_fact_answer_returns_yes_for_matching_hebrew_preference() -> None:
    facts = [
        build_fact_record(
            user_id="user-1",
            subject="user",
            predicate="likes",
            value="לרכוב על אופניים",
        )
    ]

    assert resolve_fact_answer("האם אני אוהב אופניים?", facts) == "כן, אתה אוהב אופניים."


def test_resolve_fact_answer_from_db_reads_matching_fact(db_file_path) -> None:
    database_url = f"sqlite:///{db_file_path}"
    create_all(database_url)
    session = create_session(database_url)

    try:
        insert_fact(session, user_id="user-1", subject="user", predicate="likes_drink", value="coffee")
        answer = resolve_fact_answer_from_db(session, "user-1", "What do I like to drink?")
        assert answer == "coffee"
    finally:
        session.close()


def test_resolve_fact_answer_from_db_reads_matching_hebrew_drink_fact(db_file_path) -> None:
    database_url = f"sqlite:///{db_file_path}"
    create_all(database_url)
    session = create_session(database_url)

    try:
        insert_fact(session, user_id="user-1", subject="user", predicate="likes_drink", value="קפה")
        answer = resolve_fact_answer_from_db(session, "user-1", "מה אני אוהב לשתות?")
        assert answer == "קפה"
    finally:
        session.close()


def test_resolve_fact_answer_from_db_reads_matching_preference(db_file_path) -> None:
    database_url = f"sqlite:///{db_file_path}"
    create_all(database_url)
    session = create_session(database_url)

    try:
        insert_fact(session, user_id="user-1", subject="user", predicate="likes", value="biking")
        answer = resolve_fact_answer_from_db(session, "user-1", "Do I like biking?")
        assert answer == "Yes, you like biking."
    finally:
        session.close()


def test_resolve_fact_answer_from_db_reads_matching_hebrew_preference(db_file_path) -> None:
    database_url = f"sqlite:///{db_file_path}"
    create_all(database_url)
    session = create_session(database_url)

    try:
        insert_fact(session, user_id="user-1", subject="user", predicate="likes", value="לרכוב על אופניים")
        answer = resolve_fact_answer_from_db(session, "user-1", "האם אני אוהב אופניים?")
        assert answer == "כן, אתה אוהב אופניים."
    finally:
        session.close()

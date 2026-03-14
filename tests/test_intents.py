from app.intents import classify_intent


def test_classify_memory_write() -> None:
    assert classify_intent("I like coffee") == "memory_write"


def test_classify_memory_write_for_enjoy_statement() -> None:
    assert classify_intent("I enjoy biking") == "memory_write"


def test_classify_memory_write_for_love_statement() -> None:
    assert classify_intent("I love sushi") == "memory_write"


def test_classify_memory_write_for_hebrew_preference_statement() -> None:
    assert classify_intent("אני אוהב לרכוב על אופניים") == "memory_write"


def test_classify_memory_query() -> None:
    assert classify_intent("What do I like to drink?") == "memory_query"


def test_classify_memory_query_for_hebrew_preference_question() -> None:
    assert classify_intent("האם אני אוהב אופניים?") == "memory_query"


def test_classify_open_loop_create() -> None:
    assert classify_intent("Remind me to call Yaniv tomorrow") == "open_loop_create"


def test_classify_open_loop_create_for_hebrew_reminder() -> None:
    assert classify_intent("תזכיר לי לחזור ליניב מחר") == "open_loop_create"


def test_classify_open_loop_query() -> None:
    assert classify_intent("What is open?") == "open_loop_query"


def test_classify_open_loop_query_for_hebrew_follow_up_question() -> None:
    assert classify_intent("על מה אני צריך לעשות follow-up?") == "open_loop_query"


def test_classify_general_chat() -> None:
    assert classify_intent("Tell me a joke") == "general_chat"


def test_classify_open_loop_create_for_natural_english_commitment() -> None:
    assert classify_intent("I need to talk with Yaniv tomorrow") == "open_loop_create"


def test_classify_open_loop_create_for_natural_hebrew_commitment() -> None:
    assert classify_intent("×¦×¨×™×š ×œ×—×–×•×¨ ×œ×™× ×™×‘ ×ž×—×¨") == "open_loop_create"

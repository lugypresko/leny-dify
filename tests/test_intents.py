from app.intents import classify_intent


def test_classify_memory_write() -> None:
    assert classify_intent("I like coffee") == "memory_write"


def test_classify_memory_write_for_enjoy_statement() -> None:
    assert classify_intent("I enjoy biking") == "memory_write"


def test_classify_memory_write_for_love_statement() -> None:
    assert classify_intent("I love sushi") == "memory_write"


def test_classify_memory_write_for_hebrew_preference_statement() -> None:
    assert classify_intent("×× ×™ ××•×”×‘ ×œ×¨×›×•×‘ ×¢×œ ××•×¤× ×™×™×") == "memory_write"


def test_classify_memory_write_for_remember_that_preference() -> None:
    assert classify_intent("Remember that Yair prefers WhatsApp") == "memory_write"


def test_classify_general_chat_for_maybe_preference_statement() -> None:
    assert classify_intent("Maybe I prefer email") == "general_chat"


def test_classify_memory_write_for_hebrew_prefer_statement() -> None:
    assert classify_intent("אני מעדיף פגישות בבוקר") == "memory_write"


def test_classify_memory_query() -> None:
    assert classify_intent("What do I like to drink?") == "memory_query"


def test_classify_memory_query_for_hebrew_preference_question() -> None:
    assert classify_intent("×”×× ×× ×™ ××•×”×‘ ××•×¤× ×™×™×?") == "memory_query"


def test_classify_open_loop_create() -> None:
    assert classify_intent("Remind me to call Yaniv tomorrow") == "open_loop_create"


def test_classify_open_loop_create_for_hebrew_reminder() -> None:
    assert classify_intent("×ª×–×›×™×¨ ×œ×™ ×œ×—×–×•×¨ ×œ×™× ×™×‘ ×ž×—×¨") == "open_loop_create"


def test_classify_open_loop_query() -> None:
    assert classify_intent("What is open?") == "open_loop_query"


def test_classify_open_loop_query_for_hebrew_follow_up_question() -> None:
    assert classify_intent("×¢×œ ×ž×” ×× ×™ ×¦×¨×™×š ×œ×¢×©×•×ª follow-up?") == "open_loop_query"


def test_classify_general_chat() -> None:
    assert classify_intent("Tell me a joke") == "general_chat"


def test_classify_open_loop_create_for_natural_english_commitment() -> None:
    assert classify_intent("I need to talk with Yaniv tomorrow") == "open_loop_create"


def test_classify_open_loop_create_for_natural_hebrew_commitment() -> None:
    assert classify_intent("Ã—Â¦Ã—Â¨Ã—â„¢Ã—Å¡ Ã—Å“Ã—â€”Ã—â€“Ã—â€¢Ã—Â¨ Ã—Å“Ã—â„¢Ã—Â Ã—â„¢Ã—â€˜ Ã—Å¾Ã—â€”Ã—Â¨") == "open_loop_create"

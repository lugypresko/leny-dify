from app.decisions import decide


def test_memory_write_returns_store() -> None:
    assert decide("memory_write", "I like coffee") == "STORE"


def test_open_loop_create_without_time_returns_clarify() -> None:
    assert decide("open_loop_create", "Remind me to call Yaniv") == "CLARIFY"


def test_open_loop_create_with_time_returns_execute() -> None:
    assert decide("open_loop_create", "Remind me to call Yaniv tomorrow") == "EXECUTE"


def test_open_loop_create_without_time_returns_clarify_for_hebrew() -> None:
    assert decide("open_loop_create", "תזכיר לי לחזור ליניב") == "CLARIFY"


def test_open_loop_create_with_time_returns_execute_for_hebrew() -> None:
    assert decide("open_loop_create", "תזכיר לי לחזור ליניב מחר") == "EXECUTE"


def test_general_chat_returns_respond() -> None:
    assert decide("general_chat", "Tell me a joke") == "RESPOND"

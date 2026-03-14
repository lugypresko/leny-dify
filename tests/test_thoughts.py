from app.thoughts import create_thought_entry


def test_create_thought_entry_is_append_only_shape() -> None:
    thought = create_thought_entry(
        user_id="user-1",
        kind="memory_write",
        content="I like coffee",
        source_interaction_id="interaction-1",
    )

    assert thought["kind"] == "memory_write"
    assert thought["content"] == "I like coffee"

def create_thought_entry(
    user_id: str,
    kind: str,
    content: str,
    source_interaction_id: str | None,
) -> dict[str, str | None]:
    return {
        "user_id": user_id,
        "kind": kind,
        "content": content,
        "source_interaction_id": source_interaction_id,
    }

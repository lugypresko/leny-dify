def choose_horizon(due_at: str | None) -> str:
    return "now" if due_at else "next"


def create_open_loop_entry(
    user_id: str,
    title: str,
    loop_type: str,
    due_at: str | None,
) -> dict[str, str | None]:
    return {
        "user_id": user_id,
        "title": title,
        "loop_type": loop_type,
        "status": "open",
        "horizon": choose_horizon(due_at),
        "due_at": due_at,
    }

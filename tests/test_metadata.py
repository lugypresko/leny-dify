from app.db import Base, Interaction


def test_mvp_tables_exist_in_metadata() -> None:
    assert set(Base.metadata.tables.keys()) == {
        "facts",
        "open_loops",
        "open_loop_events",
        "pending_clarifications",
        "thoughts",
        "interactions",
        "tool_execution_logs",
    }


def test_interactions_include_telegram_external_fields() -> None:
    columns = set(Interaction.__table__.columns.keys())

    assert {
        "external_update_id",
        "external_message_id",
        "external_chat_id",
        "external_user_id",
        "direction",
        "raw_update_json",
    } <= columns

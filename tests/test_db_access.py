from sqlalchemy import text

from app.db import (
    create_all,
    create_session,
    has_processed_telegram_update,
    insert_fact,
    insert_interaction,
    list_open_loops,
)


def test_insert_fact_persists_row(db_file_path) -> None:
    database_url = f"sqlite:///{db_file_path}"
    create_all(database_url)
    session = create_session(database_url)

    try:
        insert_fact(session, user_id="user-1", subject="user", predicate="likes_drink", value="coffee")
        rows = session.execute(text("SELECT value FROM facts")).fetchall()
        assert len(rows) == 1
        assert rows[0][0] == "coffee"
    finally:
        session.close()


def test_list_open_loops_returns_only_open_rows(db_file_path) -> None:
    database_url = f"sqlite:///{db_file_path}"
    create_all(database_url)
    session = create_session(database_url)

    try:
        session.execute(
            text(
                """
                INSERT INTO open_loops (user_id, title, loop_type, status, horizon, due_at, created_at, updated_at)
                VALUES ('user-1', 'Call Yaniv', 'reminder', 'open', 'now', NULL, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """
            )
        )
        session.commit()

        rows = list_open_loops(session, "user-1")
        assert len(rows) == 1
        assert rows[0].title == "Call Yaniv"
    finally:
        session.close()


def test_has_processed_telegram_update_detects_update_id(db_file_path) -> None:
    database_url = f"sqlite:///{db_file_path}"
    create_all(database_url)
    session = create_session(database_url)

    try:
        insert_interaction(
            session,
            user_id="telegram:1",
            channel="telegram",
            message="hi",
            intent="general_chat",
            decision="RESPOND",
            response="hello",
            direction="inbound",
            external_update_id="100",
            external_message_id="10",
            external_chat_id="20",
            external_user_id="1",
            raw_update_json='{"update_id":100}',
        )

        assert has_processed_telegram_update(session, "100", "10", "20") is True
        assert has_processed_telegram_update(session, "101", "11", "20") is False
    finally:
        session.close()

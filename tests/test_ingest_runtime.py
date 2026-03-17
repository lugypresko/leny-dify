from fastapi.testclient import TestClient

from app.main import app
from app.runtime import process_message


def _response_text(payload: dict) -> str:
    return payload["result"]["response"]


def test_ingest_message_returns_store_for_memory_write(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    response = client.post(
        "/ingest-message",
        json={
            "user_id": "telegram:30",
            "channel": "telegram",
            "message": "I like coffee",
            "external_update_id": "100",
            "external_message_id": "10",
            "external_chat_id": "20",
            "external_user_id": "30",
        },
    )

    body = response.json()
    assert response.status_code == 200
    assert body["intent"] == "memory_write"
    assert body["verdict"] == "STORE"
    assert body["side_effects_applied"] == ["fact_written"]
    assert body["idempotency"]["replayed"] is False


def test_ingest_message_treats_enjoy_statement_as_memory_write(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    response = client.post(
        "/ingest-message",
        json={
            "user_id": "cli:local_user",
            "channel": "cli",
            "message": "I enjoy biking",
            "external_update_id": "upd-20260313T220000000-0001",
            "external_message_id": "msg-20260313T220000000-0001",
            "external_chat_id": "cli:session_1",
            "external_user_id": "cli:local_user",
        },
    )

    body = response.json()
    assert response.status_code == 200
    assert body["intent"] == "memory_write"
    assert body["verdict"] == "STORE"


def test_ingest_message_treats_remember_that_preference_as_memory_write(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    response = client.post(
        "/ingest-message",
        json={
            "user_id": "cli:user-remember",
            "channel": "cli",
            "message": "Remember that Yair prefers WhatsApp",
            "conversation_id": "conv-remember",
            "idempotency_key": "conv-remember:msg-001",
        },
    )

    body = response.json()
    assert response.status_code == 200
    assert body["intent"] == "memory_write"
    assert body["verdict"] == "STORE"


def test_ingest_message_does_not_store_maybe_preference(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    response = client.post(
        "/ingest-message",
        json={
            "user_id": "cli:user-maybe",
            "channel": "cli",
            "message": "Maybe I prefer email",
            "conversation_id": "conv-maybe",
            "idempotency_key": "conv-maybe:msg-001",
        },
    )

    body = response.json()
    assert response.status_code == 200
    assert body["intent"] == "general_chat"
    assert body["verdict"] == "RESPOND"


def test_ingest_message_returns_memory_query_from_stored_fact(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    client.post(
        "/ingest-message",
        json={
            "user_id": "telegram:30",
            "channel": "telegram",
            "message": "I like coffee",
            "external_update_id": "100",
            "external_message_id": "10",
            "external_chat_id": "20",
            "external_user_id": "30",
        },
    )

    response = client.post(
        "/ingest-message",
        json={
            "user_id": "telegram:30",
            "channel": "telegram",
            "message": "What do I like to drink?",
            "external_update_id": "101",
            "external_message_id": "11",
            "external_chat_id": "20",
            "external_user_id": "30",
        },
    )

    body = response.json()
    assert response.status_code == 200
    assert body["intent"] == "memory_query"
    assert _response_text(body) == "coffee"


def test_ingest_message_returns_matching_preference_from_stored_fact(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    client.post(
        "/ingest-message",
        json={
            "user_id": "cli:local_user",
            "channel": "cli",
            "message": "I enjoy biking",
            "external_update_id": "upd-20260313T220500000-0001",
            "external_message_id": "msg-20260313T220500000-0001",
            "external_chat_id": "cli:session_1",
            "external_user_id": "cli:local_user",
        },
    )

    response = client.post(
        "/ingest-message",
        json={
            "user_id": "cli:local_user",
            "channel": "cli",
            "message": "Do I like biking?",
            "external_update_id": "upd-20260313T220500001-0001",
            "external_message_id": "msg-20260313T220500001-0001",
            "external_chat_id": "cli:session_1",
            "external_user_id": "cli:local_user",
        },
    )

    body = response.json()
    assert response.status_code == 200
    assert body["intent"] == "memory_query"
    assert _response_text(body) == "Yes, you like biking."


def test_ingest_message_returns_hebrew_drink_from_stored_fact(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    client.post(
        "/ingest-message",
        json={
            "user_id": "cli:hebrew_user",
            "channel": "cli",
            "message": "אני אוהב קפה",
            "external_update_id": "upd-he-drink-0001",
            "external_message_id": "msg-he-drink-0001",
            "external_chat_id": "cli:hebrew_session_1",
            "external_user_id": "cli:hebrew_user",
        },
    )

    response = client.post(
        "/ingest-message",
        json={
            "user_id": "cli:hebrew_user",
            "channel": "cli",
            "message": "מה אני אוהב לשתות?",
            "external_update_id": "upd-he-drink-0002",
            "external_message_id": "msg-he-drink-0002",
            "external_chat_id": "cli:hebrew_session_1",
            "external_user_id": "cli:hebrew_user",
        },
    )

    body = response.json()
    assert response.status_code == 200
    assert body["intent"] == "memory_query"
    assert _response_text(body) == "קפה"


def test_ingest_message_returns_matching_hebrew_preference_from_stored_fact(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    client.post(
        "/ingest-message",
        json={
            "user_id": "cli:hebrew_user",
            "channel": "cli",
            "message": "אני אוהב לרכוב על אופניים",
            "external_update_id": "upd-he-0001",
            "external_message_id": "msg-he-0001",
            "external_chat_id": "cli:hebrew_session_1",
            "external_user_id": "cli:hebrew_user",
        },
    )

    response = client.post(
        "/ingest-message",
        json={
            "user_id": "cli:hebrew_user",
            "channel": "cli",
            "message": "האם אני אוהב אופניים?",
            "external_update_id": "upd-he-0002",
            "external_message_id": "msg-he-0002",
            "external_chat_id": "cli:hebrew_session_1",
            "external_user_id": "cli:hebrew_user",
        },
    )

    body = response.json()
    assert response.status_code == 200
    assert body["intent"] == "memory_query"
    assert _response_text(body) == "כן, אתה אוהב אופניים."


def test_ingest_message_returns_clarify_for_open_loop_without_time(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    response = client.post(
        "/ingest-message",
        json={
            "user_id": "telegram:30",
            "channel": "telegram",
            "message": "Remind me to call Yaniv",
            "external_update_id": "100",
            "external_message_id": "10",
            "external_chat_id": "20",
            "external_user_id": "30",
        },
    )

    body = response.json()
    assert response.status_code == 200
    assert body["intent"] == "open_loop_create"
    assert body["verdict"] == "CLARIFY"
    assert body["clarification"]["required"] is True
    assert body["clarification"]["question"] == "When should I remind you to call Yaniv?"
    assert _response_text(body) == "When should I remind you to call Yaniv?"


def test_ingest_message_returns_clarify_for_hebrew_open_loop_without_time(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    response = client.post(
        "/ingest-message",
        json={
            "user_id": "cli:hebrew_user",
            "channel": "cli",
            "message": "תזכיר לי לחזור ליניב",
            "external_update_id": "upd-he-0003",
            "external_message_id": "msg-he-0003",
            "external_chat_id": "cli:hebrew_session_1",
            "external_user_id": "cli:hebrew_user",
        },
    )

    body = response.json()
    assert response.status_code == 200
    assert body["intent"] == "open_loop_create"
    assert body["verdict"] == "CLARIFY"
    assert body["clarification"]["required"] is True


def test_ingest_message_persists_open_loop_and_returns_summary(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    create_response = client.post(
        "/ingest-message",
        json={
            "user_id": "telegram:30",
            "channel": "telegram",
            "message": "Remind me to call Yaniv tomorrow",
            "external_update_id": "100",
            "external_message_id": "10",
            "external_chat_id": "20",
            "external_user_id": "30",
        },
    )

    query_response = client.post(
        "/ingest-message",
        json={
            "user_id": "telegram:30",
            "channel": "telegram",
            "message": "What is open?",
            "external_update_id": "101",
            "external_message_id": "11",
            "external_chat_id": "20",
            "external_user_id": "30",
        },
    )

    assert create_response.status_code == 200
    assert create_response.json()["verdict"] == "EXECUTE"
    assert query_response.status_code == 200
    assert query_response.json()["intent"] == "open_loop_query"
    assert "Yaniv" in _response_text(query_response.json())


def test_ingest_message_persists_hebrew_open_loop_and_returns_summary(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    create_response = client.post(
        "/ingest-message",
        json={
            "user_id": "cli:hebrew_user",
            "channel": "cli",
            "message": "תזכיר לי לחזור ליניב מחר",
            "external_update_id": "upd-he-0004",
            "external_message_id": "msg-he-0004",
            "external_chat_id": "cli:hebrew_session_1",
            "external_user_id": "cli:hebrew_user",
        },
    )

    query_response = client.post(
        "/ingest-message",
        json={
            "user_id": "cli:hebrew_user",
            "channel": "cli",
            "message": "מה פתוח?",
            "external_update_id": "upd-he-0005",
            "external_message_id": "msg-he-0005",
            "external_chat_id": "cli:hebrew_session_1",
            "external_user_id": "cli:hebrew_user",
        },
    )

    assert create_response.status_code == 200
    assert create_response.json()["verdict"] == "EXECUTE"
    assert query_response.status_code == 200
    assert query_response.json()["intent"] == "open_loop_query"
    assert "ליניב" in _response_text(query_response.json())


def test_ingest_message_accepts_telegram_external_ids(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    response = client.post(
        "/ingest-message",
        json={
            "user_id": "telegram:30",
            "channel": "telegram",
            "message": "I like coffee",
            "external_update_id": "100",
            "external_message_id": "10",
            "external_chat_id": "20",
            "external_user_id": "30",
        },
    )

    assert response.status_code == 200
    assert response.json()["verdict"] == "STORE"


def test_ingest_message_dedupes_telegram_retry(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)
    payload = {
        "user_id": "telegram:30",
        "channel": "telegram",
        "message": "I like coffee",
        "external_update_id": "100",
        "external_message_id": "10",
        "external_chat_id": "20",
        "external_user_id": "30",
    }

    first = client.post("/ingest-message", json=payload)
    second = client.post("/ingest-message", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    assert _response_text(second.json()) == "Duplicate update ignored."
    assert second.json()["idempotency"]["replayed"] is True


def test_ingest_message_dedupes_dify_idempotency_key(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)
    payload = {
        "user_id": "dify:user-123",
        "channel": "dify",
        "message": "Remind me to call Dana tomorrow",
        "conversation_id": "conv-1",
        "idempotency_key": "dify:conv-1:msg-1",
    }

    first = client.post("/ingest-message", json=payload)
    second = client.post("/ingest-message", json=payload)
    query = client.post(
        "/ingest-message",
        json={
            "user_id": "dify:user-123",
            "channel": "dify",
            "message": "What is open?",
            "conversation_id": "conv-1",
            "idempotency_key": "dify:conv-1:msg-2",
        },
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["idempotency"]["replayed"] is True
    assert second.json()["side_effects_applied"] == []
    assert _response_text(query.json()).count("Dana") == 1


def test_process_message_returns_store_for_memory_write(db_file_path) -> None:
    database_url = f"sqlite:///{db_file_path}"

    result = process_message(
        database_url=database_url,
        user_id="telegram:30",
        channel="telegram",
        message="I like coffee",
    )

    assert result.intent == "memory_write"
    assert result.decision == "STORE"
    assert isinstance(result.interaction_id, int)


def test_ingest_message_persists_natural_english_open_loop_and_returns_summary(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    create_response = client.post(
        "/ingest-message",
        json={
            "user_id": "ui:user-natural-en",
            "channel": "ui",
            "message": "I need to talk with Yaniv tomorrow",
            "conversation_id": "conv-natural-en",
            "idempotency_key": "conv-natural-en:msg-1",
        },
    )

    query_response = client.post(
        "/ingest-message",
        json={
            "user_id": "ui:user-natural-en",
            "channel": "ui",
            "message": "What is open?",
            "conversation_id": "conv-natural-en",
            "idempotency_key": "conv-natural-en:msg-2",
        },
    )

    assert create_response.status_code == 200
    assert create_response.json()["intent"] == "open_loop_create"
    assert create_response.json()["verdict"] == "EXECUTE"
    assert query_response.status_code == 200
    assert query_response.json()["intent"] == "open_loop_query"
    assert "Yaniv" in _response_text(query_response.json())


def test_ingest_message_persists_natural_hebrew_open_loop_and_returns_summary(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    create_response = client.post(
        "/ingest-message",
        json={
            "user_id": "ui:user-natural-he",
            "channel": "ui",
            "message": "×¦×¨×™×š ×œ×—×–×•×¨ ×œ×™× ×™×‘ ×ž×—×¨",
            "conversation_id": "conv-natural-he",
            "idempotency_key": "conv-natural-he:msg-1",
        },
    )

    query_response = client.post(
        "/ingest-message",
        json={
            "user_id": "ui:user-natural-he",
            "channel": "ui",
            "message": "×ž×” ×¤×ª×•×—?",
            "conversation_id": "conv-natural-he",
            "idempotency_key": "conv-natural-he:msg-2",
        },
    )

    assert create_response.status_code == 200
    assert create_response.json()["intent"] == "open_loop_create"
    assert create_response.json()["verdict"] == "EXECUTE"
    assert query_response.status_code == 200
    assert query_response.json()["intent"] == "open_loop_query"
    assert "×œ×™× ×™×‘" in _response_text(query_response.json())

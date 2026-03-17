from fastapi.testclient import TestClient

from app.main import app


def _response_text(payload: dict) -> str:
    return payload["result"]["response"]


def test_ingest_message_greeting_asks_how_to_address_user(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    response = client.post(
        "/ingest-message",
        json={
            "user_id": "ui:greeting-user",
            "channel": "ui",
            "message": "היי לני",
            "conversation_id": "conv-greeting",
            "idempotency_key": "conv-greeting:msg-001",
        },
    )

    assert response.status_code == 200
    assert response.json()["verdict"] == "RESPOND"
    assert "איך תרצה שאפנה אליך" in _response_text(response.json())


def test_ingest_message_saves_preferred_name_after_greeting(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    client.post(
        "/ingest-message",
        json={
            "user_id": "ui:address-user",
            "channel": "ui",
            "message": "היי לני",
            "conversation_id": "conv-address",
            "idempotency_key": "conv-address:msg-001",
        },
    )

    response = client.post(
        "/ingest-message",
        json={
            "user_id": "ui:address-user",
            "channel": "ui",
            "message": "תקרא לי ירון",
            "conversation_id": "conv-address",
            "idempotency_key": "conv-address:msg-002",
        },
    )

    assert response.status_code == 200
    assert response.json()["verdict"] == "RESPOND"
    assert "ירון" in _response_text(response.json())

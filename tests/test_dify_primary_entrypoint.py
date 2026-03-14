import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.mark.parametrize(
    ("message", "expected_intent", "expected_verdict", "expected_side_effects"),
    [
        ("I enjoy biking", "memory_write", "STORE", ["fact_written"]),
        ("What day is it today?", "weekday_query", "RESPOND", []),
        ("Remind me to call Dana tomorrow", "open_loop_create", "EXECUTE", ["open_loop_created"]),
        ("What is open?", "open_loop_query", "RESPOND", []),
    ],
)
def test_dify_primary_entrypoint_envelope(
    monkeypatch,
    db_file_path,
    message: str,
    expected_intent: str,
    expected_verdict: str,
    expected_side_effects: list[str],
) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    response = client.post(
        "/ingest-message",
        json={
            "user_id": "dify:user-123",
            "channel": "dify",
            "message": message,
            "conversation_id": "conv-e2e",
            "idempotency_key": f"dify:conv-e2e:{expected_intent}",
        },
    )

    body = response.json()
    assert response.status_code == 200
    assert body["intent"] == expected_intent
    assert body["verdict"] == expected_verdict
    assert "response" in body["result"]
    assert body["side_effects_applied"] == expected_side_effects
    assert body["idempotency"]["replayed"] is False


def test_dify_primary_entrypoint_clarification(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    response = client.post(
        "/ingest-message",
        json={
            "user_id": "dify:user-123",
            "channel": "dify",
            "message": "Remind me to call Yaniv",
            "conversation_id": "conv-e2e",
            "idempotency_key": "dify:conv-e2e:clarify",
        },
    )

    body = response.json()
    assert response.status_code == 200
    assert body["intent"] == "open_loop_create"
    assert body["verdict"] == "CLARIFY"
    assert body["clarification"]["required"] is True
    assert body["clarification"]["question"] == "When should I remind you to call Yaniv?"
    assert body["side_effects_applied"] == []


def test_dify_primary_entrypoint_idempotent_replay(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)
    payload = {
        "user_id": "dify:user-123",
        "channel": "dify",
        "message": "Remind me to call Dana tomorrow",
        "conversation_id": "conv-e2e",
        "idempotency_key": "dify:conv-e2e:replay-1",
    }

    first = client.post("/ingest-message", json=payload)
    second = client.post("/ingest-message", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["idempotency"]["replayed"] is True
    assert second.json()["side_effects_applied"] == []

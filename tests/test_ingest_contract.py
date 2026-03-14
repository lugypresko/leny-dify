from app.schemas import IngestMessageRequest
from fastapi.testclient import TestClient

from app.main import app


def test_ingest_request_accepts_external_ids() -> None:
    payload = IngestMessageRequest(
        user_id="telegram:30",
        channel="telegram",
        message="I like coffee",
        external_update_id="100",
        external_message_id="10",
        external_chat_id="20",
        external_user_id="30",
    )

    assert payload.external_update_id == "100"


def test_ingest_message_contract_exists(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    response = client.post(
        "/ingest-message",
        json={
            "user_id": "dify:user-123",
            "channel": "dify",
            "message": "Remind me to follow up with Yaniv tomorrow",
            "conversation_id": "conv-456",
            "idempotency_key": "dify:conv-456:msg-001",
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "verdict": "EXECUTE",
        "intent": "open_loop_create",
        "result": {
            "response": "Open loop created.",
        },
        "clarification": {
            "required": False,
            "question": None,
            "clarification_id": None,
        },
        "side_effects_applied": ["open_loop_created"],
        "idempotency": {
            "key": "dify:conv-456:msg-001",
            "replayed": False,
        },
    }

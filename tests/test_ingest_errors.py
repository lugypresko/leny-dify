from fastapi.testclient import TestClient

from app.main import app


def test_ingest_rejects_empty_message() -> None:
    client = TestClient(app)

    response = client.post(
        "/ingest-message",
        json={
            "user_id": "telegram:30",
            "channel": "telegram",
            "message": "",
            "external_update_id": "100",
            "external_message_id": "10",
            "external_chat_id": "20",
            "external_user_id": "30",
        },
    )

    assert response.status_code == 422


def test_ingest_rejects_telegram_requests_without_external_ids() -> None:
    client = TestClient(app)

    response = client.post(
        "/ingest-message",
        json={
            "user_id": "telegram:30",
            "channel": "telegram",
            "message": "I like coffee",
        },
    )

    assert response.status_code == 400
    assert response.json()["error"] == "bad_request"

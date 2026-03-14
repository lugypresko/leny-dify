from fastapi.testclient import TestClient

from app.main import app


def test_daily_digest_returns_open_loop_summary(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    client.post(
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

    response = client.post(
        "/daily-digest",
        json={"user_id": "telegram:30", "channel": "telegram"},
    )

    assert response.status_code == 200
    assert "response" in response.json()
    assert "Yaniv" in response.json()["response"]

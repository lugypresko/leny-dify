from fastapi.testclient import TestClient

from app.main import app


def test_telegram_webhook_ignores_non_text_update(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    response = client.post(
        "/telegram/webhook",
        json={
            "update_id": 100,
            "message": {
                "message_id": 10,
                "chat": {"id": 20},
                "from": {"id": 30},
            },
        },
    )

    assert response.status_code == 200
    assert response.json() == {"status": "ignored"}


def test_telegram_webhook_processes_text_update(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
    sent_messages: list[tuple[str, str]] = []

    def fake_send(bot_token: str, chat_id: str, text: str) -> dict:
        sent_messages.append((chat_id, text))
        return {"ok": True}

    monkeypatch.setattr("app.main.send_telegram_message", fake_send)
    client = TestClient(app)

    response = client.post(
        "/telegram/webhook",
        json={
            "update_id": 100,
            "message": {
                "message_id": 10,
                "chat": {"id": 20},
                "from": {"id": 30},
                "text": "I like coffee",
            },
        },
    )

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert sent_messages == [("20", "Stored memory.")]


def test_telegram_webhook_dedupes_retry(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
    send_count = {"value": 0}

    def fake_send(bot_token: str, chat_id: str, text: str) -> dict:
        send_count["value"] += 1
        return {"ok": True}

    monkeypatch.setattr("app.main.send_telegram_message", fake_send)
    client = TestClient(app)
    payload = {
        "update_id": 100,
        "message": {
            "message_id": 10,
            "chat": {"id": 20},
            "from": {"id": 30},
            "text": "I like coffee",
        },
    }

    first = client.post("/telegram/webhook", json=payload)
    second = client.post("/telegram/webhook", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json() == {"status": "duplicate"}
    assert send_count["value"] == 1

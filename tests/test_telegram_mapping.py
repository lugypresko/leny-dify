from app.telegram import extract_telegram_message


def test_extract_telegram_message_maps_text_update() -> None:
    update = {
        "update_id": 100,
        "message": {
            "message_id": 10,
            "chat": {"id": 20},
            "from": {"id": 30},
            "text": "I like coffee",
        },
    }

    result = extract_telegram_message(update)

    assert result is not None
    assert result["user_id"] == "telegram:30"
    assert result["message"] == "I like coffee"
    assert result["external_update_id"] == "100"


def test_extract_telegram_message_returns_none_for_non_text_update() -> None:
    update = {
        "update_id": 100,
        "message": {
            "message_id": 10,
            "chat": {"id": 20},
            "from": {"id": 30},
        },
    }

    assert extract_telegram_message(update) is None

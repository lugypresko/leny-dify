from app.telegram import build_send_message_payload


def test_build_send_message_payload_maps_reply() -> None:
    payload = build_send_message_payload(chat_id="20", text="Stored memory.")

    assert payload == {"chat_id": "20", "text": "Stored memory."}

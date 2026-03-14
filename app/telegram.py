from __future__ import annotations

import json
from typing import Any

import httpx


def extract_telegram_message(update: dict[str, Any]) -> dict[str, str] | None:
    message = update.get("message")
    if not isinstance(message, dict):
        return None

    text = message.get("text")
    if not isinstance(text, str) or not text.strip():
        return None

    from_user = message.get("from", {})
    chat = message.get("chat", {})

    user_id = str(from_user.get("id"))
    chat_id = str(chat.get("id"))
    message_id = str(message.get("message_id"))
    update_id = str(update.get("update_id"))

    return {
        "user_id": f"telegram:{user_id}",
        "channel": "telegram",
        "message": text,
        "external_update_id": update_id,
        "external_message_id": message_id,
        "external_chat_id": chat_id,
        "external_user_id": user_id,
        "raw_update_json": json.dumps(update, ensure_ascii=True),
    }


def build_send_message_payload(chat_id: str, text: str) -> dict[str, str]:
    return {"chat_id": chat_id, "text": text}


def send_telegram_message(bot_token: str, chat_id: str, text: str) -> dict[str, Any]:
    response = httpx.post(
        f"https://api.telegram.org/bot{bot_token}/sendMessage",
        json=build_send_message_payload(chat_id=chat_id, text=text),
        timeout=20.0,
    )
    response.raise_for_status()
    return response.json()


def set_telegram_webhook(bot_token: str, webhook_url: str, secret_token: str | None = None) -> dict[str, Any]:
    payload = {"url": webhook_url}
    if secret_token:
        payload["secret_token"] = secret_token
    response = httpx.post(
        f"https://api.telegram.org/bot{bot_token}/setWebhook",
        json=payload,
        timeout=20.0,
    )
    response.raise_for_status()
    return response.json()

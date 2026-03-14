import json
from io import StringIO

import pytest

from scripts import lenny_cli


def test_build_payload_includes_cli_external_ids() -> None:
    payload = lenny_cli.build_payload("I enjoy biking", run_prefix="20260313T214512123", message_number=1)

    assert payload == {
        "user_id": "cli:local_user",
        "channel": "cli",
        "message": "I enjoy biking",
        "external_user_id": "cli:local_user",
        "external_chat_id": "cli:session_1",
        "external_message_id": "msg-20260313T214512123-0001",
        "external_update_id": "upd-20260313T214512123-0001",
    }


def test_generate_run_prefix_is_used_to_make_single_shot_ids_unique(monkeypatch: pytest.MonkeyPatch) -> None:
    prefixes = iter(["20260313T214512123", "20260313T214512456"])
    monkeypatch.setattr(lenny_cli, "generate_run_prefix", lambda: next(prefixes))

    first = lenny_cli.build_payload_for_run("I enjoy biking")
    second = lenny_cli.build_payload_for_run("Do I like biking?")

    assert first["external_message_id"] == "msg-20260313T214512123-0001"
    assert second["external_message_id"] == "msg-20260313T214512456-0001"
    assert first["external_update_id"] != second["external_update_id"]


def test_format_success_output_includes_interaction_id() -> None:
    rendered = lenny_cli.format_success_output(
        {
            "response": "Stored memory.",
            "decision": "STORE",
            "intent": "memory_write",
            "interaction_id": 12,
        }
    )

    assert "response: Stored memory." in rendered
    assert "verdict: STORE" in rendered
    assert "intent: memory_write" in rendered
    assert "interaction_id: 12" in rendered


def test_send_message_posts_payload_and_returns_json(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, object] = {}

    class FakeResponse:
        status = 200

        def read(self) -> bytes:
            return json.dumps(
                {
                    "response": "Stored memory.",
                    "decision": "STORE",
                    "intent": "memory_write",
                    "interaction_id": 8,
                }
            ).encode("utf-8")

    class FakeContext:
        def __init__(self, request):
            captured["request"] = request

        def __enter__(self):
            return FakeResponse()

        def __exit__(self, exc_type, exc, tb):
            return False

    def fake_urlopen(request, timeout: int):
        captured["timeout"] = timeout
        return FakeContext(request)

    monkeypatch.setattr(lenny_cli.request, "urlopen", fake_urlopen)

    payload = lenny_cli.build_payload("I enjoy biking", run_prefix="20260313T214512123", message_number=1)
    body = lenny_cli.send_message("http://127.0.0.1:8000", payload)

    sent = captured["request"]
    assert sent.full_url == "http://127.0.0.1:8000/ingest-message"
    assert sent.get_method() == "POST"
    assert sent.get_header("Content-type") == "application/json"
    assert captured["timeout"] == 15
    assert body["interaction_id"] == 8


def test_run_interactive_stops_on_exit(monkeypatch: pytest.MonkeyPatch) -> None:
    inputs = iter(["I enjoy biking", "exit"])
    output = StringIO()

    monkeypatch.setattr("builtins.input", lambda _: next(inputs))
    monkeypatch.setattr(
        lenny_cli,
        "send_message",
        lambda api_base_url, payload: {
            "response": f"Received: {payload['message']}",
            "decision": "RESPOND",
            "intent": "general_chat",
            "interaction_id": 3,
        },
    )

    lenny_cli.run_interactive("http://127.0.0.1:8000", output)

    rendered = output.getvalue()
    assert "response: Received: I enjoy biking" in rendered
    assert "interaction_id: 3" in rendered
    assert "bye" in rendered.lower()

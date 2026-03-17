from fastapi.testclient import TestClient
from pathlib import Path

from app.main import app


def test_ui_shell_route_serves_html() -> None:
    client = TestClient(app)

    response = client.get("/ui")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Lenny" in response.text


def test_ui_shell_contains_timeline_composer_and_open_loops_strip() -> None:
    client = TestClient(app)

    response = client.get("/ui")

    assert 'data-testid="chat-shell"' in response.text
    assert 'data-testid="timeline"' in response.text
    assert 'data-testid="composer-form"' in response.text
    assert 'data-testid="open-loops-strip"' in response.text
    assert 'data-testid="status-region"' not in response.text
    assert "No open loops" in response.text


def test_ui_bootstraps_capture_assistant_and_merged_state_cards() -> None:
    client = TestClient(app)

    response = client.get("/ui")

    assert 'data-turn-part="capture"' in response.text
    assert 'data-turn-part="assistant-message"' in response.text
    assert 'data-card-kind="merged-state"' in response.text
    assert 'data-card-kind="recall"' not in response.text
    assert 'data-card-kind="resurface"' not in response.text
    assert "<time" in response.text


def test_ui_cards_expose_continuity_states_without_continuity_items() -> None:
    client = TestClient(app)

    response = client.get("/ui")

    assert 'data-continuity="known"' in response.text
    assert 'data-continuity="open"' in response.text
    assert 'data-item-type="continuity"' not in response.text


def test_ui_keeps_retry_action_without_extra_layout_region() -> None:
    client = TestClient(app)

    response = client.get("/ui")

    assert 'id="retry-button"' in response.text
    assert 'id="reset-session-button"' in response.text


def test_plain_assistant_messages_do_not_render_cards() -> None:
    client = TestClient(app)

    response = client.get("/ui-static/app.js")

    assert 'if (item.type === "assistant_message")' in response.text
    assert 'data-turn-part="assistant-message"' in response.text
    assert "merged-state" in response.text
    assert "clarification_needed" in response.text
    assert 'kind: "error"' in response.text


def test_ui_javascript_defines_timeline_normalization() -> None:
    client = TestClient(app)

    response = client.get("/ui-static/app.js")

    assert response.status_code == 200
    assert "const chatService" in response.text
    assert "normalizeTimelineResponse" in response.text
    assert "capture" in response.text
    assert "openLoops" in response.text


def test_ui_javascript_uses_ui_message_transport() -> None:
    client = TestClient(app)

    response = client.get("/ui-static/app.js")

    assert 'fetch("/ui/message"' in response.text
    assert 'channel: "ui"' in response.text
    assert "conversation_id" in response.text
    assert "idempotency_key" in response.text
    assert "primary_state" in response.text
    assert "optional_card" in response.text
    assert "open_loops_snapshot" in response.text
    assert "verdict" not in response.text
    assert "result.response" not in response.text


def test_ui_javascript_tracks_pending_clarification_context() -> None:
    client = TestClient(app)

    response = client.get("/ui-static/app.js")

    assert "pendingClarification" in response.text
    assert "resetSessionState" in response.text
    assert "data-quick-reply-value" in response.text
    assert "selected-reply" in response.text
    assert "composeClarificationReply" not in response.text


def test_ui_javascript_formats_timestamps_for_timeline_items() -> None:
    client = TestClient(app)

    response = client.get("/ui-static/app.js")

    assert "formatTimestamp" in response.text
    assert "timestampLabel" in response.text


def test_ui_javascript_implements_local_progress_chain() -> None:
    client = TestClient(app)

    response = client.get("/ui-static/app.js")

    assert "assistant_progress" in response.text
    assert "PROGRESS_LABELS" in response.text
    assert "Understood" in response.text
    assert "Analyzed" in response.text
    assert "Ready" in response.text
    assert "Completed" in response.text
    assert 'data-turn-part="assistant-progress"' in response.text
    assert "advanceProgressState" in response.text
    assert "replaceProgressIndicator" in response.text
    assert 'primary_state === "thinking"' not in response.text


def test_ui_state_spec_uses_canonical_contract_names() -> None:
    contents = Path("features/chat-ui-foundation-v1/03_ui_states.md").read_text(encoding="utf-8")

    assert "## 1. normal" in contents
    assert "## 2. clarification_needed" in contents
    assert "## 3. open_loop_created" in contents
    assert "## 4. memory_saved" in contents
    assert "## 5. error" in contents
    assert "Understood" in contents
    assert "Analyzed" in contents
    assert "Ready" in contents
    assert "Completed" in contents
    assert "not part of `UIResponse.primary_state`" in contents
    assert "idle" not in contents
    assert "needs_clarification" not in contents
    assert "action_created" not in contents
    assert "partial_result" not in contents

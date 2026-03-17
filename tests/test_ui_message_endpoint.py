import sqlite3
from fastapi.testclient import TestClient
from datetime import timedelta
from sqlalchemy import select

from app.main import app
from app.db import PendingClarification, create_all, create_session, upsert_pending_clarification


def test_ui_message_endpoint_returns_ui_response(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    response = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-123",
            "channel": "ui",
            "message": "I like coffee",
            "conversation_id": "conv-123",
            "idempotency_key": "conv-123:msg-001",
        },
    )

    assert response.status_code == 200
    assert response.json()["primary_state"] == "memory_saved"
    assert response.json()["assistant_text"] == "Got it. I will treat that as a stable preference."
    assert response.json()["meta"]["idempotency_status"] == "new"
    assert "verdict" not in response.json()


def test_ui_message_endpoint_returns_memory_saved_for_remember_that(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    response = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-remember",
            "channel": "ui",
            "message": "Remember that Yair prefers WhatsApp",
            "conversation_id": "conv-remember-ui",
            "idempotency_key": "conv-remember-ui:msg-001",
        },
    )

    assert response.status_code == 200
    assert response.json()["primary_state"] == "memory_saved"
    assert response.json()["optional_card"]["title"] == "Yair prefers WhatsApp"


def test_ui_message_endpoint_keeps_maybe_preference_as_normal(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    response = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-maybe",
            "channel": "ui",
            "message": "Maybe I prefer email",
            "conversation_id": "conv-maybe-ui",
            "idempotency_key": "conv-maybe-ui:msg-001",
        },
    )

    assert response.status_code == 200
    assert response.json()["primary_state"] == "normal"
    assert response.json()["optional_card"] is None


def test_ui_message_endpoint_marks_replayed_responses(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)
    payload = {
        "user_id": "ui:user-123",
        "channel": "ui",
        "message": "I like coffee",
        "conversation_id": "conv-123",
        "idempotency_key": "conv-123:msg-001",
    }

    first = client.post("/ui/message", json=payload)
    second = client.post("/ui/message", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["meta"]["idempotency_status"] == "replayed"


def test_legacy_ingest_endpoint_remains_unchanged(monkeypatch, db_file_path) -> None:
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
    assert response.json()["verdict"] == "EXECUTE"
    assert response.json()["intent"] == "open_loop_create"
    assert "primary_state" not in response.json()


def test_ui_message_endpoint_resolves_pending_clarification(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    first = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-clarify",
            "channel": "ui",
            "message": "Remind me to call Dana",
            "conversation_id": "conv-clarify",
            "idempotency_key": "conv-clarify:msg-001",
        },
    )
    second = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-clarify",
            "channel": "ui",
            "message": "Tomorrow morning",
            "conversation_id": "conv-clarify",
            "idempotency_key": "conv-clarify:msg-002",
        },
    )

    assert first.status_code == 200
    assert first.json()["primary_state"] == "clarification_needed"
    assert second.status_code == 200
    assert second.json()["primary_state"] == "open_loop_created"
    assert second.json()["optional_card"]["title"] == "call Dana"
    assert len(second.json()["open_loops_snapshot"]) == 1


def test_ui_message_endpoint_keeps_clarification_on_invalid_answer(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-invalid",
            "channel": "ui",
            "message": "Remind me to call Dana",
            "conversation_id": "conv-invalid",
            "idempotency_key": "conv-invalid:msg-001",
        },
    )
    response = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-invalid",
            "channel": "ui",
            "message": "Maybe",
            "conversation_id": "conv-invalid",
            "idempotency_key": "conv-invalid:msg-002",
        },
    )

    assert response.status_code == 200
    assert response.json()["primary_state"] == "clarification_needed"


def test_ui_message_endpoint_keeps_clarification_on_hebrew_fuzzy_answer(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-invalid-he",
            "channel": "ui",
            "message": "תזכיר לי לדבר עם דנה",
            "conversation_id": "conv-invalid-he",
            "idempotency_key": "conv-invalid-he:msg-001",
        },
    )
    response = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-invalid-he",
            "channel": "ui",
            "message": "כשיהיה זמן",
            "conversation_id": "conv-invalid-he",
            "idempotency_key": "conv-invalid-he:msg-002",
        },
    )

    assert response.status_code == 200
    assert response.json()["primary_state"] == "clarification_needed"


def test_ui_message_endpoint_topic_switch_cancels_pending_clarification(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-switch",
            "channel": "ui",
            "message": "Remind me to call Dana",
            "conversation_id": "conv-switch",
            "idempotency_key": "conv-switch:msg-001",
        },
    )
    switched = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-switch",
            "channel": "ui",
            "message": "What time is it?",
            "conversation_id": "conv-switch",
            "idempotency_key": "conv-switch:msg-002",
        },
    )
    after_cancel = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-switch",
            "channel": "ui",
            "message": "Tomorrow morning",
            "conversation_id": "conv-switch",
            "idempotency_key": "conv-switch:msg-003",
        },
    )

    assert switched.status_code == 200
    assert switched.json()["primary_state"] == "normal"
    assert after_cancel.status_code == 200
    assert after_cancel.json()["primary_state"] == "normal"


def test_ui_message_endpoint_does_not_resume_expired_clarification(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    database_url = f"sqlite:///{db_file_path}"
    client = TestClient(app)

    first = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-expired",
            "channel": "ui",
            "message": "Remind me to call Dana",
            "conversation_id": "conv-expired",
            "idempotency_key": "conv-expired:msg-001",
        },
    )

    session = create_session(database_url)
    try:
        pending = session.execute(
            select(PendingClarification).where(PendingClarification.user_id == "ui:user-expired")
        ).scalar_one()
        pending.updated_at = pending.updated_at - timedelta(hours=2)
        session.commit()
    finally:
        session.close()

    second = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-expired",
            "channel": "ui",
            "message": "Tomorrow morning",
            "conversation_id": "conv-expired",
            "idempotency_key": "conv-expired:msg-002",
        },
    )

    assert first.status_code == 200
    assert first.json()["primary_state"] == "clarification_needed"
    assert second.status_code == 200
    assert second.json()["primary_state"] == "normal"
    assert second.json()["optional_card"] is None


def test_ui_message_endpoint_overwrites_existing_clarification_with_new_capture(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-overwrite",
            "channel": "ui",
            "message": "Remind me to call Dana",
            "conversation_id": "conv-overwrite",
            "idempotency_key": "conv-overwrite:msg-001",
        },
    )
    second = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-overwrite",
            "channel": "ui",
            "message": "Remind me to send the invoice",
            "conversation_id": "conv-overwrite",
            "idempotency_key": "conv-overwrite:msg-002",
        },
    )
    resolved = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-overwrite",
            "channel": "ui",
            "message": "Tomorrow afternoon",
            "conversation_id": "conv-overwrite",
            "idempotency_key": "conv-overwrite:msg-003",
        },
    )

    assert second.status_code == 200
    assert second.json()["primary_state"] == "clarification_needed"
    assert "send the invoice" in second.json()["assistant_text"]
    assert resolved.status_code == 200
    assert resolved.json()["primary_state"] == "open_loop_created"
    assert resolved.json()["optional_card"]["title"] == "send the invoice"


def test_ui_message_endpoint_greeting_asks_how_to_address_user(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    response = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-greeting",
            "channel": "ui",
            "message": "היי לני",
            "conversation_id": "conv-greeting",
            "idempotency_key": "conv-greeting:msg-001",
        },
    )

    assert response.status_code == 200
    assert response.json()["primary_state"] == "normal"
    assert "איך תרצה שאפנה אליך" in response.json()["assistant_text"]


def test_ui_message_endpoint_saves_preferred_name_after_greeting(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-address",
            "channel": "ui",
            "message": "היי לני",
            "conversation_id": "conv-address",
            "idempotency_key": "conv-address:msg-001",
        },
    )
    response = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-address",
            "channel": "ui",
            "message": "תקרא לי ירון",
            "conversation_id": "conv-address",
            "idempotency_key": "conv-address:msg-002",
        },
    )

    assert response.status_code == 200
    assert response.json()["primary_state"] == "normal"
    assert "ירון" in response.json()["assistant_text"]


def test_ui_message_endpoint_greeting_uses_saved_preferred_name(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-known-name",
            "channel": "ui",
            "message": "היי לני",
            "conversation_id": "conv-known-name",
            "idempotency_key": "conv-known-name:msg-001",
        },
    )
    client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-known-name",
            "channel": "ui",
            "message": "ירון",
            "conversation_id": "conv-known-name",
            "idempotency_key": "conv-known-name:msg-002",
        },
    )
    response = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-known-name",
            "channel": "ui",
            "message": "שלום",
            "conversation_id": "conv-known-name",
            "idempotency_key": "conv-known-name:msg-003",
        },
    )

    assert response.status_code == 200
    assert response.json()["primary_state"] == "normal"
    assert "ירון" in response.json()["assistant_text"]


def test_ui_message_endpoint_returns_memory_saved_for_hebrew_preference(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    response = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-hebrew-memory",
            "channel": "ui",
            "message": "אני מעדיף פגישות בבוקר",
            "conversation_id": "conv-hebrew-memory",
            "idempotency_key": "conv-hebrew-memory:msg-001",
        },
    )

    assert response.status_code == 200
    assert response.json()["primary_state"] == "memory_saved"


def test_ui_message_endpoint_closes_open_loop_from_natural_hebrew_done_phrase(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-close-natural",
            "channel": "ui",
            "message": "תזכיר לי לדבר עם יניב מחר",
            "conversation_id": "conv-close-natural",
            "idempotency_key": "conv-close-natural:msg-001",
        },
    )
    close_response = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-close-natural",
            "channel": "ui",
            "message": "דיברתי עם יניב",
            "conversation_id": "conv-close-natural",
            "idempotency_key": "conv-close-natural:msg-002",
        },
    )
    query_response = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-close-natural",
            "channel": "ui",
            "message": "מה פתוח לי?",
            "conversation_id": "conv-close-natural",
            "idempotency_key": "conv-close-natural:msg-003",
        },
    )

    assert close_response.status_code == 200
    assert "done" in close_response.json()["assistant_text"].lower()
    assert query_response.status_code == 200
    assert query_response.json()["open_loops_snapshot"] == []


def test_ui_message_endpoint_closes_open_loop_from_hebrew_closed_phrase(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-close-closed",
            "channel": "ui",
            "message": "תזכיר לי לדבר עם יניב מחר",
            "conversation_id": "conv-close-closed",
            "idempotency_key": "conv-close-closed:msg-001",
        },
    )
    close_response = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-close-closed",
            "channel": "ui",
            "message": "יניב ואני נפגשנו - סגור",
            "conversation_id": "conv-close-closed",
            "idempotency_key": "conv-close-closed:msg-002",
        },
    )
    query_response = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-close-closed",
            "channel": "ui",
            "message": "מה פתוח לי?",
            "conversation_id": "conv-close-closed",
            "idempotency_key": "conv-close-closed:msg-003",
        },
    )

    assert close_response.status_code == 200
    assert "done" in close_response.json()["assistant_text"].lower()
    assert query_response.status_code == 200
    assert query_response.json()["open_loops_snapshot"] == []


def test_ui_message_endpoint_updates_existing_reminder_time(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-update-loop",
            "channel": "ui",
            "message": "תזכיר לי לדבר עם דנה",
            "conversation_id": "conv-update-loop",
            "idempotency_key": "conv-update-loop:msg-001",
        },
    )
    client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-update-loop",
            "channel": "ui",
            "message": "מחר ב-10",
            "conversation_id": "conv-update-loop",
            "idempotency_key": "conv-update-loop:msg-002",
        },
    )
    response = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-update-loop",
            "channel": "ui",
            "message": "תזיז את התזכורת עם דנה ל-11",
            "conversation_id": "conv-update-loop",
            "idempotency_key": "conv-update-loop:msg-003",
        },
    )

    assert response.status_code == 200
    assert response.json()["primary_state"] == "open_loop_created"
    assert response.json()["assistant_text"] == "Done."
    assert len(response.json()["open_loops_snapshot"]) == 1
    assert response.json()["open_loops_snapshot"][0]["dueLabel"] == "11"


def test_ui_message_endpoint_clarifies_missing_time_for_schedule_request(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    response = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-schedule",
            "channel": "ui",
            "message": "תקבע לי פגישה עם יואב",
            "conversation_id": "conv-schedule",
            "idempotency_key": "conv-schedule:msg-001",
        },
    )

    assert response.status_code == 200
    assert response.json()["primary_state"] == "clarification_needed"
    assert response.json()["assistant_text"] == "When should I schedule it?"


def test_ui_message_endpoint_returns_weather_answer_for_tomorrow(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    response = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-weather",
            "channel": "ui",
            "message": "מה מזג האוויר מחר?",
            "conversation_id": "conv-weather",
            "idempotency_key": "conv-weather:msg-001",
        },
    )

    assert response.status_code == 200
    assert response.json()["primary_state"] == "normal"
    assert response.json()["assistant_text"] == "25°C, sunny."
def test_pending_clarification_persists_mission_context(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    database_url = f"sqlite:///{db_file_path}"
    create_all(database_url)
    session = create_session(database_url)

    try:
        row = upsert_pending_clarification(
            session,
            user_id="ui:user-mission-context",
            conversation_id="conv-mission-context",
            original_message="תכין לי אסטרטגיית שיווק",
            question="What’s the goal?",
            missing_field="goal",
            clarification_kind="mission",
            clarification_context='{"task_type":"marketing_strategy","goal":null,"target_audience":null}',
        )
        stored = session.execute(
            select(PendingClarification).where(PendingClarification.user_id == "ui:user-mission-context")
        ).scalar_one()
    finally:
        session.close()

    assert row.clarification_kind == "mission"
    assert row.clarification_context is not None
    assert stored.clarification_kind == "mission"
    assert "marketing_strategy" in stored.clarification_context


def test_ui_message_endpoint_clarifies_missing_goal_for_mission_request(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    database_url = f"sqlite:///{db_file_path}"
    client = TestClient(app)

    response = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-mission-goal",
            "channel": "ui",
            "message": "תכין לי אסטרטגיית שיווק",
            "conversation_id": "conv-mission-goal",
            "idempotency_key": "conv-mission-goal:msg-001",
        },
    )

    session = create_session(database_url)
    try:
        pending = session.execute(
            select(PendingClarification).where(PendingClarification.user_id == "ui:user-mission-goal")
        ).scalar_one()
    finally:
        session.close()

    assert response.status_code == 200
    assert response.json()["primary_state"] == "clarification_needed"
    assert response.json()["assistant_text"] == "What's the goal?"
    assert pending.clarification_kind == "mission"
    assert pending.clarification_context is not None


def test_ui_message_endpoint_continues_mission_clarification_until_ready(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    database_url = f"sqlite:///{db_file_path}"
    client = TestClient(app)

    first = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-mission-flow",
            "channel": "ui",
            "message": "תכין לי אסטרטגיית שיווק",
            "conversation_id": "conv-mission-flow",
            "idempotency_key": "conv-mission-flow:msg-001",
        },
    )
    session = create_session(database_url)
    try:
        first_pending = session.execute(
            select(PendingClarification).where(PendingClarification.user_id == "ui:user-mission-flow")
        ).scalar_one()
    finally:
        session.close()

    second = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-mission-flow",
            "channel": "ui",
            "message": "לידים",
            "conversation_id": "conv-mission-flow",
            "idempotency_key": "conv-mission-flow:msg-002",
        },
    )
    session = create_session(database_url)
    try:
        second_pending = session.execute(
            select(PendingClarification).where(PendingClarification.user_id == "ui:user-mission-flow")
        ).scalar_one()
    finally:
        session.close()

    third = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-mission-flow",
            "channel": "ui",
            "message": "CTOs SaaS 50-200",
            "conversation_id": "conv-mission-flow",
            "idempotency_key": "conv-mission-flow:msg-003",
        },
    )

    assert first.status_code == 200
    assert first.json()["primary_state"] == "clarification_needed"
    assert first.json()["assistant_text"] == "What's the goal?"
    assert first_pending.clarification_kind == "mission"
    assert first_pending.missing_field == "goal"
    assert second.status_code == 200
    assert second.json()["primary_state"] == "clarification_needed"
    assert second.json()["assistant_text"] == "Who's the audience?"
    assert second_pending.clarification_kind == "mission"
    assert second_pending.missing_field == "target_audience"
    assert "leads" in second_pending.clarification_context
    assert third.status_code == 200
    assert third.json()["primary_state"] == "normal"
    assert third.json()["assistant_text"].startswith("Here's what I understand:")
    assert "marketing strategy" in third.json()["assistant_text"].lower()
    assert "ctos" in third.json()["assistant_text"].lower()
    assert "lead" in third.json()["assistant_text"].lower()

    session = create_session(database_url)
    try:
        remaining = session.execute(
            select(PendingClarification).where(PendingClarification.user_id == "ui:user-mission-flow")
        ).scalar_one_or_none()
    finally:
        session.close()

    assert remaining is None


def test_ui_message_endpoint_overwrites_pending_mission_clarification_with_new_capture(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    database_url = f"sqlite:///{db_file_path}"
    client = TestClient(app)

    first = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-mission-overwrite",
            "channel": "ui",
            "message": "תכין לי אסטרטגיית שיווק",
            "conversation_id": "conv-mission-overwrite",
            "idempotency_key": "conv-mission-overwrite:msg-001",
        },
    )
    second = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-mission-overwrite",
            "channel": "ui",
            "message": "תכין לי אסטרטגיית שיווק עבור CTOs SaaS 50-200",
            "conversation_id": "conv-mission-overwrite",
            "idempotency_key": "conv-mission-overwrite:msg-002",
        },
    )

    session = create_session(database_url)
    try:
        pending = session.execute(
            select(PendingClarification).where(PendingClarification.user_id == "ui:user-mission-overwrite")
        ).scalar_one()
    finally:
        session.close()

    assert first.status_code == 200
    assert first.json()["primary_state"] == "clarification_needed"
    assert second.status_code == 200
    assert second.json()["primary_state"] == "clarification_needed"
    assert second.json()["assistant_text"] == "What's the goal?"
    assert pending.clarification_kind == "mission"
    assert pending.original_message == "תכין לי אסטרטגיית שיווק עבור CTOs SaaS 50-200"
    assert "CTOs SaaS 50-200" in pending.clarification_context


def test_ui_message_endpoint_cancels_pending_mission_clarification_on_topic_switch(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    database_url = f"sqlite:///{db_file_path}"
    client = TestClient(app)

    client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-mission-switch",
            "channel": "ui",
            "message": "תכין לי אסטרטגיית שיווק",
            "conversation_id": "conv-mission-switch",
            "idempotency_key": "conv-mission-switch:msg-001",
        },
    )
    switched = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-mission-switch",
            "channel": "ui",
            "message": "What time is it?",
            "conversation_id": "conv-mission-switch",
            "idempotency_key": "conv-mission-switch:msg-002",
        },
    )

    session = create_session(database_url)
    try:
        pending = session.execute(
            select(PendingClarification).where(PendingClarification.user_id == "ui:user-mission-switch")
        ).scalar_one_or_none()
    finally:
        session.close()

    assert switched.status_code == 200
    assert switched.json()["primary_state"] == "normal"
    assert pending is None


def test_ui_message_endpoint_treats_reminder_requests_as_separate_from_mission_clarification(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    database_url = f"sqlite:///{db_file_path}"
    client = TestClient(app)

    client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-mission-vs-reminder",
            "channel": "ui",
            "message": "תכין לי אסטרטגיית שיווק",
            "conversation_id": "conv-mission-vs-reminder",
            "idempotency_key": "conv-mission-vs-reminder:msg-001",
        },
    )
    reminder = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-mission-vs-reminder",
            "channel": "ui",
            "message": "Remind me to call Dana",
            "conversation_id": "conv-mission-vs-reminder",
            "idempotency_key": "conv-mission-vs-reminder:msg-002",
        },
    )

    session = create_session(database_url)
    try:
        pending = session.execute(
            select(PendingClarification).where(PendingClarification.user_id == "ui:user-mission-vs-reminder")
        ).scalar_one()
    finally:
        session.close()

    assert reminder.status_code == 200
    assert reminder.json()["primary_state"] == "clarification_needed"
    assert reminder.json()["assistant_text"] == "When should I remind you to call Dana?"
    assert pending.clarification_kind == "reminder"


def test_ui_message_endpoint_mission_clarification_times_out_after_one_hour(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    database_url = f"sqlite:///{db_file_path}"
    client = TestClient(app)

    client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-mission-timeout",
            "channel": "ui",
            "message": "תכין לי אסטרטגיית שיווק",
            "conversation_id": "conv-mission-timeout",
            "idempotency_key": "conv-mission-timeout:msg-001",
        },
    )

    session = create_session(database_url)
    try:
        pending = session.execute(
            select(PendingClarification).where(PendingClarification.user_id == "ui:user-mission-timeout")
        ).scalar_one()
        pending.updated_at = pending.updated_at - timedelta(hours=2)
        session.commit()
    finally:
        session.close()

    response = client.post(
        "/ui/message",
        json={
            "user_id": "ui:user-mission-timeout",
            "channel": "ui",
            "message": "leads",
            "conversation_id": "conv-mission-timeout",
            "idempotency_key": "conv-mission-timeout:msg-002",
        },
    )

    session = create_session(database_url)
    try:
        remaining = session.execute(
            select(PendingClarification).where(PendingClarification.user_id == "ui:user-mission-timeout")
        ).scalar_one_or_none()
    finally:
        session.close()

    assert response.status_code == 200
    assert response.json()["primary_state"] == "normal"
    assert remaining is None


def test_create_all_upgrades_legacy_pending_clarifications_schema(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    database_url = f"sqlite:///{db_file_path}"

    with sqlite3.connect(db_file_path) as conn:
        conn.execute(
            """
            CREATE TABLE pending_clarifications (
                id INTEGER PRIMARY KEY,
                user_id VARCHAR(255) NOT NULL,
                conversation_id VARCHAR(255),
                original_message TEXT NOT NULL,
                question TEXT NOT NULL,
                missing_field VARCHAR(50) DEFAULT 'time',
                created_at DATETIME,
                updated_at DATETIME
            )
            """
        )
        conn.execute(
            """
            INSERT INTO pending_clarifications
                (user_id, conversation_id, original_message, question, missing_field, created_at, updated_at)
            VALUES
                (?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """,
            ("ui:user-legacy", "conv-legacy", "Remind me to call Dana", "When should I remind you?", "time"),
        )
        conn.commit()

    create_all(database_url)

    session = create_session(database_url)
    try:
        row = session.execute(
            select(PendingClarification).where(PendingClarification.user_id == "ui:user-legacy")
        ).scalar_one()
        columns = {column[1] for column in sqlite3.connect(db_file_path).execute("PRAGMA table_info(pending_clarifications)")}
    finally:
        session.close()

    assert row.original_message == "Remind me to call Dana"
    assert row.clarification_kind == "reminder"
    assert row.clarification_context is None
    assert "clarification_kind" in columns
    assert "clarification_context" in columns

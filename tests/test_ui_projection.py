from app.contracts.ui_response import OpenLoopSnapshotItem
from app.projection.ui_projection import project_runtime_outcome_to_ui_response
from app.runtime import RuntimeOutcome


class FakeOpenLoopStore:
    def __init__(self, items: list[OpenLoopSnapshotItem]) -> None:
        self.items = items

    def list_open_loop_snapshot_items(self, user_id: str) -> list[OpenLoopSnapshotItem]:
        return self.items


def test_projection_maps_store_to_memory_saved() -> None:
    outcome = RuntimeOutcome(
        primary_state="memory_saved",
        assistant_text="Stored memory.",
        source_message="Remember that Yair prefers WhatsApp",
        retryable=False,
    )

    response = project_runtime_outcome_to_ui_response(
        runtime_outcome=outcome,
        user_id="user-123",
        trace_id="trc_001",
        replayed=False,
        open_loop_store=FakeOpenLoopStore([]),
    )

    assert response.primary_state == "memory_saved"
    assert response.optional_card is not None
    assert response.optional_card.kind == "consequence"
    assert response.optional_card.continuity == "known"
    assert response.meta.idempotency_status == "new"


def test_projection_maps_clarify_to_clarification_needed() -> None:
    outcome = RuntimeOutcome(
        primary_state="clarification_needed",
        assistant_text="When should I remind you to call Dana?",
        source_message="Remind me to call Dana",
        retryable=False,
    )

    response = project_runtime_outcome_to_ui_response(
        runtime_outcome=outcome,
        user_id="user-123",
        trace_id="trc_002",
        replayed=False,
        open_loop_store=FakeOpenLoopStore([]),
    )

    assert response.primary_state == "clarification_needed"
    assert response.optional_card is not None
    assert response.optional_card.kind == "clarification"
    assert response.optional_quick_replies == ["Tomorrow morning", "This afternoon"]


def test_projection_maps_open_loop_create_to_open_loop_created() -> None:
    outcome = RuntimeOutcome(
        primary_state="open_loop_created",
        assistant_text="Open loop created.",
        source_message="Remind me to call Dana tomorrow morning",
        retryable=False,
    )

    response = project_runtime_outcome_to_ui_response(
        runtime_outcome=outcome,
        user_id="user-123",
        trace_id="trc_003",
        replayed=False,
        open_loop_store=FakeOpenLoopStore(
            [OpenLoopSnapshotItem(id="1", title="Call Dana", dueLabel="Tomorrow morning")]
        ),
    )

    assert response.primary_state == "open_loop_created"
    assert response.optional_card is not None
    assert response.optional_card.continuity == "open"
    assert response.open_loops_snapshot[0].title == "Call Dana"


def test_projection_maps_plain_response_to_normal() -> None:
    outcome = RuntimeOutcome(
        primary_state="normal",
        assistant_text="Received: hello",
        source_message="hello",
        retryable=False,
    )

    response = project_runtime_outcome_to_ui_response(
        runtime_outcome=outcome,
        user_id="user-123",
        trace_id="trc_004",
        replayed=False,
        open_loop_store=FakeOpenLoopStore([]),
    )

    assert response.primary_state == "normal"
    assert response.optional_card is None


def test_projection_maps_blocked_approval_to_error() -> None:
    outcome = RuntimeOutcome(
        primary_state="error",
        assistant_text="That action is not supported yet.",
        source_message="Send a message to Dana",
        retryable=False,
        blocked_reason="approval_required",
    )

    response = project_runtime_outcome_to_ui_response(
        runtime_outcome=outcome,
        user_id="user-123",
        trace_id="trc_005",
        replayed=False,
        open_loop_store=FakeOpenLoopStore([]),
    )

    assert response.primary_state == "error"
    assert response.optional_card is not None
    assert response.optional_card.kind == "error"
    assert response.meta.retryable is False


def test_projection_marks_replayed_meta() -> None:
    outcome = RuntimeOutcome(
        primary_state="normal",
        assistant_text="Received: hello again",
        source_message="hello again",
        retryable=False,
    )

    response = project_runtime_outcome_to_ui_response(
        runtime_outcome=outcome,
        user_id="user-123",
        trace_id="trc_006",
        replayed=True,
        open_loop_store=FakeOpenLoopStore([]),
    )

    assert response.meta.idempotency_status == "replayed"

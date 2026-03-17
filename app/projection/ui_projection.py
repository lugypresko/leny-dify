from __future__ import annotations

from app.adapters.open_loop_store import OpenLoopStoreAdapter
from app.contracts.ui_response import UICard, UIMeta, UIResponse
from app.runtime import RuntimeOutcome


def _normalize_title(source_message: str) -> str:
    text = source_message.strip().rstrip(".!?")
    lowered = text.lower()
    if lowered.startswith("remember that "):
        return text[len("Remember that ") :]
    if lowered.startswith("remind me to "):
        return text[len("Remind me to ") :].rstrip(".!?")
    return text


def _clarification_quick_replies(response_text: str) -> list[str] | None:
    lowered = response_text.lower()
    if lowered.startswith("when ") or "when should" in lowered:
        return ["Tomorrow morning", "This afternoon"]
    return None


def _build_meta(trace_id: str, replayed: bool, retryable: bool) -> UIMeta:
    return UIMeta(
        trace_id=trace_id,
        idempotency_status="replayed" if replayed else "new",
        retryable=retryable,
    )


def project_runtime_outcome_to_ui_response(
    *,
    runtime_outcome: RuntimeOutcome,
    user_id: str,
    trace_id: str,
    replayed: bool,
    open_loop_store: OpenLoopStoreAdapter,
) -> UIResponse:
    if runtime_outcome.blocked_reason == "approval_required":
        return UIResponse(
            assistant_text=runtime_outcome.assistant_text,
            primary_state="error",
            optional_card=UICard(
                kind="error",
                eyebrow="Action unavailable",
                title="Approval flow not available",
                body="This request cannot continue until approval support exists.",
                continuity="pending",
            ),
            open_loops_snapshot=open_loop_store.list_open_loop_snapshot_items(user_id),
            meta=_build_meta(trace_id, replayed, retryable=False),
        )

    if runtime_outcome.primary_state == "memory_saved":
        return UIResponse(
            assistant_text=runtime_outcome.assistant_text,
            primary_state="memory_saved",
            optional_card=UICard(
                kind="consequence",
                eyebrow="Memory saved",
                title=_normalize_title(runtime_outcome.source_message),
                body="This preference is now available for future recall.",
                continuity="known",
            ),
            open_loops_snapshot=open_loop_store.list_open_loop_snapshot_items(user_id),
            meta=_build_meta(trace_id, replayed, retryable=False),
        )

    if runtime_outcome.primary_state == "clarification_needed":
        return UIResponse(
            assistant_text=runtime_outcome.assistant_text,
            primary_state="clarification_needed",
            optional_card=UICard(
                kind="clarification",
                eyebrow="Clarification needed",
                title="Missing time",
                body="I need one more detail before I create this reminder.",
                continuity="pending",
            ),
            optional_quick_replies=_clarification_quick_replies(runtime_outcome.assistant_text),
            open_loops_snapshot=open_loop_store.list_open_loop_snapshot_items(user_id),
            meta=_build_meta(trace_id, replayed, retryable=False),
        )

    if runtime_outcome.primary_state == "open_loop_created":
        return UIResponse(
            assistant_text=runtime_outcome.assistant_text,
            primary_state="open_loop_created",
            optional_card=UICard(
                kind="consequence",
                eyebrow="Open loop created",
                title=_normalize_title(runtime_outcome.source_message),
                body="This reminder is now active.",
                continuity="open",
            ),
            open_loops_snapshot=open_loop_store.list_open_loop_snapshot_items(user_id),
            meta=_build_meta(trace_id, replayed, retryable=False),
        )

    if runtime_outcome.primary_state == "error":
        return UIResponse(
            assistant_text=runtime_outcome.assistant_text,
            primary_state="error",
            optional_card=UICard(
                kind="error",
                eyebrow="Something went wrong",
                title="Request not completed",
                body="Please try again or rephrase the request.",
                continuity="pending",
            ),
            open_loops_snapshot=open_loop_store.list_open_loop_snapshot_items(user_id),
            meta=_build_meta(trace_id, replayed, retryable=runtime_outcome.retryable),
        )

    return UIResponse(
        assistant_text=runtime_outcome.assistant_text,
        primary_state="normal",
        open_loops_snapshot=open_loop_store.list_open_loop_snapshot_items(user_id),
        meta=_build_meta(trace_id, replayed, retryable=runtime_outcome.retryable),
    )

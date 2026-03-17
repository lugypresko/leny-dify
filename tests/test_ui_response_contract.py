import pytest
from pydantic import ValidationError

from app.contracts.ui_response import OpenLoopSnapshotItem, UICard, UIMeta, UIResponse


def test_ui_response_contract_accepts_valid_payload() -> None:
    response = UIResponse(
        assistant_text="Got it.",
        primary_state="memory_saved",
        optional_card=UICard(
            kind="consequence",
            eyebrow="Memory saved",
            title="Yair prefers WhatsApp",
            body="This preference is now available for future recall.",
            continuity="known",
        ),
        open_loops_snapshot=[
            OpenLoopSnapshotItem(
                id="loop_001",
                title="Call Dana",
                dueLabel="Tomorrow morning",
            )
        ],
        meta=UIMeta(
            trace_id="trc_001",
            idempotency_status="new",
            retryable=False,
        ),
    )

    assert response.primary_state == "memory_saved"
    assert response.optional_card is not None
    assert response.optional_card.kind == "consequence"
    assert response.meta.idempotency_status == "new"


def test_ui_response_contract_rejects_unknown_primary_state() -> None:
    with pytest.raises(ValidationError):
        UIResponse(
            assistant_text="Hi",
            primary_state="partial_result",
            open_loops_snapshot=[],
            meta=UIMeta(
                trace_id="trc_002",
                idempotency_status="new",
                retryable=False,
            ),
        )


def test_ui_response_contract_requires_complete_meta() -> None:
    with pytest.raises(ValidationError):
        UIMeta(
            trace_id="trc_003",
            idempotency_status="new",
        )

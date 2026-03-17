from typing import Literal

from pydantic import BaseModel


UIPrimaryState = Literal[
    "normal",
    "memory_saved",
    "clarification_needed",
    "open_loop_created",
    "recall",
    "resurface",
    "approval_required",
    "error",
]

UICardKind = Literal[
    "consequence",
    "recall",
    "resurface",
    "clarification",
    "approval",
    "error",
]

UIContinuity = Literal["known", "pending", "open", "closed"]
UIIdempotencyStatus = Literal["new", "replayed"]


class UIMeta(BaseModel):
    trace_id: str
    idempotency_status: UIIdempotencyStatus
    retryable: bool


class OpenLoopSnapshotItem(BaseModel):
    id: str
    title: str
    dueLabel: str


class UICard(BaseModel):
    kind: UICardKind
    eyebrow: str
    title: str
    body: str
    continuity: UIContinuity | None = None


class UIResponse(BaseModel):
    assistant_text: str
    primary_state: UIPrimaryState
    optional_card: UICard | None = None
    optional_quick_replies: list[str] | None = None
    open_loops_snapshot: list[OpenLoopSnapshotItem]
    meta: UIMeta

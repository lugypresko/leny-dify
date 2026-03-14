from pydantic import BaseModel, Field


class IngestMessageRequest(BaseModel):
    user_id: str
    channel: str
    message: str = Field(min_length=1, max_length=1000)
    conversation_id: str | None = None
    idempotency_key: str | None = None
    external_update_id: str | None = None
    external_message_id: str | None = None
    external_chat_id: str | None = None
    external_user_id: str | None = None


class IngestResult(BaseModel):
    response: str


class IngestClarification(BaseModel):
    required: bool
    question: str | None = None
    clarification_id: str | None = None


class IngestIdempotency(BaseModel):
    key: str | None = None
    replayed: bool


class IngestMessageResponse(BaseModel):
    verdict: str
    intent: str
    result: IngestResult
    clarification: IngestClarification
    side_effects_applied: list[str] = Field(default_factory=list)
    idempotency: IngestIdempotency


class DailyDigestRequest(BaseModel):
    user_id: str
    channel: str


class DailyDigestResponse(BaseModel):
    response: str


class StatsResponse(BaseModel):
    interactions: int
    facts: int
    open_loops_open: int
    open_loops_resolved: int
    tool_executions: int

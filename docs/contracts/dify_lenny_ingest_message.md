# Dify to Lenny `/ingest-message` Contract

## Rule

Dify renders decisions. FastAPI makes decisions.

Dify must never infer business meaning from a partial response and must never hold binding business state.

## Request

`POST /ingest-message`

```json
{
  "user_id": "dify:user-123",
  "channel": "dify",
  "message": "Remind me to follow up with Yaniv tomorrow",
  "conversation_id": "conv-456",
  "idempotency_key": "dify:conv-456:msg-001"
}
```

## Response Envelope

```json
{
  "verdict": "EXECUTE|RESPOND|CLARIFY|REJECT|STORE",
  "intent": "string",
  "result": {
    "response": "string"
  },
  "clarification": {
    "required": false,
    "question": null,
    "clarification_id": null
  },
  "side_effects_applied": [],
  "idempotency": {
    "key": "string",
    "replayed": false
  }
}
```

## Rendering Rules

- Dify displays `result.response` to the user.
- Dify may render `clarification.question` when `clarification.required=true`.
- Dify must not invent clarification text.
- Dify must not interpret `side_effects_applied` as permission to perform writes.
- Dify must treat `idempotency.replayed=true` as a replayed result, not as a new business event.

## Safety Rules

- FastAPI owns clarification semantics.
- FastAPI plus Postgres own duplicate-write prevention.
- Postgres remains the source of truth for facts, open loops, and interactions.
- Dify variables may support UI flow only and must not become business memory.

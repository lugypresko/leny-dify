# Dify Primary Entrypoint Integration

This is the intended adapter path for Dify as the primary conversational shell:

```text
User -> Dify Chatflow -> FastAPI /ingest-message -> Postgres -> FastAPI envelope -> Dify render
```

Dify remains an adapter only.

## App Type

Use a minimal `Chatflow` or `Workflow App` with a single canonical message path.

## Minimal Workflow Shape

1. User Input
2. HTTP Request
3. Answer
4. Clarification render path when `clarification.required=true`
5. Safe fallback path when HTTP fails

## HTTP Request Node

- Method: `POST`
- URL: `http://<lenny-core>/ingest-message`
- Headers:

```json
{
  "Content-Type": "application/json"
}
```

- Body:

```json
{
  "user_id": "dify:{{sys.user_id}}",
  "channel": "dify",
  "message": "{{sys.query}}",
  "conversation_id": "{{sys.conversation_id}}",
  "idempotency_key": "dify:{{sys.conversation_id}}:{{sys.message_id}}"
}
```

## Returned Envelope

FastAPI returns a full envelope:

```json
{
  "verdict": "EXECUTE",
  "intent": "open_loop_create",
  "result": {
    "response": "Open loop created."
  },
  "clarification": {
    "required": false,
    "question": null,
    "clarification_id": null
  },
  "side_effects_applied": ["open_loop_created"],
  "idempotency": {
    "key": "dify:conv-456:msg-001",
    "replayed": false
  }
}
```

## Rendering Rules

- Dify renders `result.response`
- If `clarification.required=true`, Dify renders `clarification.question`
- Dify must not invent its own clarification semantics
- Dify must not write business state
- Dify must not dedupe
- Dify must not classify
- Dify must not decide

## Clarification Example

Request:

```json
{
  "user_id": "dify:user-123",
  "channel": "dify",
  "message": "Remind me to call Yaniv",
  "conversation_id": "conv-456",
  "idempotency_key": "dify:conv-456:msg-002"
}
```

Response:

```json
{
  "verdict": "CLARIFY",
  "intent": "open_loop_create",
  "result": {
    "response": "When should I remind you to call Yaniv?"
  },
  "clarification": {
    "required": true,
    "question": "When should I remind you to call Yaniv?",
    "clarification_id": "dify:user-123:conv-456:clarify"
  },
  "side_effects_applied": [],
  "idempotency": {
    "key": "dify:conv-456:msg-002",
    "replayed": false
  }
}
```

## Fallback

If the HTTP node fails, return a short safe fallback such as:

```text
Lenny is temporarily unavailable.
```

This fallback must not perform any business write and must not guess intent.

## Adapter Boundary

Dify must not:

- dedupe
- classify
- decide
- store business memory
- own clarification sufficiency
- write to the application DB

FastAPI owns all of that.

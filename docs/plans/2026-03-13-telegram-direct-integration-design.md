# Telegram Direct Integration Design

## Goal

Connect Telegram directly to the FastAPI runtime before introducing Dify as a front layer.

This phase adds:

- Telegram bot webhook handling
- Telegram send-message support
- Telegram-specific ingest mapping
- dedupe using external identifiers
- real end-to-end verification criteria

## Scope

This design covers:

- `POST /telegram/webhook`
- Telegram Bot API calls needed for webhook setup and replies
- database schema changes required for Telegram traceability
- verification expectations for real Telegram flows

This phase does not yet add:

- Dify in the live path
- advanced Telegram command handling
- media/file support
- non-text conversational features

## Target Runtime Path

The temporary direct runtime path becomes:

```text
Telegram
  ->
FastAPI
  ->
Postgres
  ->
Telegram reply
```

Later, Dify can be inserted in front of `FastAPI` once this path is stable.

## Core Rules

### 1. Webhook-First

Telegram will push updates to a public webhook endpoint:

- `POST /telegram/webhook`

### 2. Text-Only For v1

If an update does not contain `message.text`, the server must:

- return `200 OK`
- create no business side effects
- send no Telegram reply

This avoids processing unsupported Telegram updates during v1.

### 3. Stable Internal Identity

Internal user identity for v1 is:

```text
telegram:{from.id}
```

This is sufficient for a single-channel Telegram runtime.

### 4. Dedupe Is Mandatory

Telegram can retry webhook deliveries.

The runtime must dedupe incoming updates before processing.

Primary dedupe key:

- `external_update_id`

Secondary dedupe key:

- `external_message_id + external_chat_id`

If a duplicate is detected:

- return `200 OK`
- do not reprocess
- do not send a second reply

## Schema Changes

The `interactions` table should be extended with:

- `external_update_id`
- `external_message_id`
- `external_chat_id`
- `external_user_id`
- `direction`
- `raw_update_json` optional

### Why `raw_update_json`

It is not required for product behavior, but it is cheap and useful for debugging.

It should be stored if practical in v1 because webhook debugging is much easier with raw update visibility.

### Direction

`direction` should distinguish:

- `inbound`
- `outbound`

This helps trace request/reply behavior from Telegram.

## Mapping Rules

Telegram update fields map to the runtime as follows:

- `update.update_id` -> `external_update_id`
- `message.message_id` -> `external_message_id`
- `message.chat.id` -> `external_chat_id`
- `message.from.id` -> `external_user_id`
- `message.text` -> `message`
- `channel` -> `telegram`
- `user_id` -> `telegram:{from.id}`

## Webhook Runtime Flow

1. Telegram sends an update to `POST /telegram/webhook`
2. FastAPI validates the update shape
3. If the update lacks `message.text`, return `200 OK`
4. Check dedupe against stored external identifiers
5. If duplicate, return `200 OK`
6. Map Telegram fields into the internal runtime request
7. Invoke the same runtime logic used by `/ingest-message`
8. Persist inbound and outbound interaction rows
9. Send reply through Telegram Bot API `sendMessage`
10. Return `200 OK`

## Telegram Send Mapping

Outbound reply mapping:

- `chat_id` -> `message.chat.id`
- `text` -> runtime `response`

No advanced formatting is required for v1.

Plain text is sufficient.

## Telegram Client

The runtime should add a minimal Telegram client with:

- `set_webhook`
- `send_message`

These functions are enough for v1.

The webhook setup can be triggered through:

- a startup script
- a manual helper command
- or a one-time setup endpoint if needed

The design does not require auto-registration on every app boot.

## API Shape

### `POST /telegram/webhook`

Input:

- raw Telegram update JSON

Output:

- `200 OK` on accepted, ignored, or duplicate update
- stable error response only for internal server failure

The endpoint should be safe for Telegram retries.

## Verification Criteria

“Telegram connected” must mean all of the following happened in reality:

1. bot webhook was set successfully
2. inbound Telegram message reached FastAPI
3. the message was processed through runtime logic
4. DB side effects were written correctly
5. reply was sent back to Telegram

## Required Real E2E Scenarios

We should only claim Telegram integration after running and documenting:

1. `memory_write`
2. `memory_query`
3. `open_loop_create` with enough information
4. `open_loop_create` requiring clarification
5. `open_loop_query`

For each scenario, the verification record must include:

- inbound message
- returned Telegram response
- DB side effects
- pass/fail verdict

## Approaches Considered

### Option 1: Dedicated Telegram webhook endpoint that calls shared runtime logic

Pros:

- clean
- testable
- keeps `/ingest-message` reusable for future Dify integration

Cons:

- requires extracting shared runtime code path

### Option 2: Telegram webhook endpoint that self-calls `/ingest-message` over HTTP

Pros:

- simple conceptually

Cons:

- unnecessary indirection
- harder to debug
- more brittle

### Option 3: Merge Telegram and generic ingest into one endpoint

Pros:

- smallest route count

Cons:

- transport concerns leak into business API
- makes later Dify integration messier

### Recommendation

Choose Option 1.

## Open Implementation Details

These belong in the implementation plan:

- exact Telegram update schema handling
- exact error handling for Telegram API failures
- exact place to register webhook
- exact method for storing `raw_update_json`

# Dify Telegram Trigger Integration Design

## Goal

Move the live Telegram entry path from direct FastAPI webhook handling to:

```text
Telegram
  ->
Dify Telegram Trigger
  ->
HTTP call to /ingest-message
  ->
Postgres
  ->
Dify reply to Telegram
```

while keeping Dify as an adapter only.

## Architectural Rule

Dify must not become a business-logic layer.

Dify responsibilities are limited to:

- receiving Telegram updates through the official Telegram Trigger plugin
- mapping trigger fields into the HTTP request payload
- calling `POST /ingest-message`
- returning `response` to Telegram

Dify must not:

- dedupe updates
- classify intents
- decide business outcomes
- write directly to the application database
- own truth or operational state

All of that remains in `FastAPI` and `Postgres`.

## Core API Contract Change

`POST /ingest-message` must accept both business data and Telegram transport metadata.

For Telegram requests, the minimum accepted payload becomes:

```json
{
  "user_id": "telegram:123456",
  "channel": "telegram",
  "message": "I like coffee",
  "external_update_id": "1001",
  "external_message_id": "55",
  "external_chat_id": "123456",
  "external_user_id": "123456"
}
```

## Validation Rules

For `channel = telegram`:

- `external_update_id` is required
- `external_message_id` is required
- `external_chat_id` is required
- `external_user_id` is required

If any are missing:

- return validation failure
- do not process
- do not write side effects

For non-Telegram channels, these fields may remain optional.

## Dedupe Rule

Dedupe remains only in `FastAPI`.

Primary dedupe key:

- `external_update_id`

Secondary dedupe key:

- `external_message_id + external_chat_id`

This guarantees:

- retries do not duplicate writes
- application trust does not depend on Dify behavior
- forensic debugging remains possible

## Database Requirements

The `interactions` table already needs to hold:

- `external_update_id`
- `external_message_id`
- `external_chat_id`
- `external_user_id`
- `direction`
- `raw_update_json` optional where applicable

For the Dify path:

- Dify will send the external ids
- FastAPI persists them
- `raw_update_json` may remain empty if the full Telegram envelope is not forwarded

## Dify Workflow Design

### App Type

Use `Workflow App`.

### Nodes

Minimum workflow:

1. `Telegram Trigger`
2. `HTTP Request`
3. `Answer/Reply`

### HTTP Request Node

- Method: `POST`
- URL: `http://<lenny-core>/ingest-message`
- Header: `Content-Type: application/json`

Body mapping must include:

```json
{
  "user_id": "telegram:{{trigger.from.id}}",
  "channel": "telegram",
  "message": "{{trigger.message.text}}",
  "external_update_id": "{{trigger.update_id}}",
  "external_message_id": "{{trigger.message.message_id}}",
  "external_chat_id": "{{trigger.message.chat.id}}",
  "external_user_id": "{{trigger.from.id}}"
}
```

### Reply Mapping

Read `response` from the JSON returned by FastAPI and pass it directly back to Telegram through the workflow reply node.

## Behavior Expectations

### What Dify Does

- receives event
- maps fields
- sends HTTP request
- returns text reply

### What FastAPI Does

- validates request
- dedupes
- classifies
- decides
- reads and writes DB state
- returns response payload

## Required Real E2E Scenarios

We should only claim Telegram via Dify is working after five real Telegram-triggered scenarios are run and documented:

1. `memory_write`
2. `memory_query`
3. `open_loop_create`
4. clarification case
5. `open_loop_query`

For each scenario, the verification record must capture:

- Telegram input
- HTTP payload shape received by FastAPI
- DB side effects
- returned Telegram response
- verdict

## Approaches Considered

### Option 1: Dify Telegram Trigger as adapter, FastAPI owns logic

Pros:

- consistent with architecture
- simplest trustworthy model
- Dify remains replaceable

Cons:

- requires Dify payload mapping discipline

### Option 2: Let Dify do partial dedupe or routing

Pros:

- less logic in FastAPI

Cons:

- weakens trust boundary
- breaks single decision authority

### Recommendation

Choose Option 1.

## Open Implementation Details

These belong in the implementation plan:

- exact request schema changes
- exact validation error shape for missing Telegram metadata
- exact Dify variable names from the Telegram Trigger plugin
- exact E2E verification template for Dify-driven runs

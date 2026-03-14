# Lenny COS DB And Dify Integration Design

## Goal

Extend the ultra-lean MVP so it is ready for real Dify integration by:

- adding a real Postgres schema
- adding DB-backed runtime access
- wiring `POST /ingest-message` to the database
- adding a minimal `POST /daily-digest` endpoint
- documenting the exact Dify UI setup for the smallest useful workflow

## Scope

This design extends the existing MVP in `lenny defy/`.

It does not add:

- a full Telegram adapter
- a full context assembler
- advanced open-loop lifecycle automation
- Dify export artifacts

The focus is:

- make `FastAPI` integration-ready
- make persistence real
- keep Dify configuration manual but fully documented

## Product Direction

The runtime remains:

```text
Telegram
  ->
Dify
  ->
Lenny Core (FastAPI)
  ->
Postgres
```

The authority boundary remains unchanged:

- Dify orchestrates
- Lenny Core decides
- Postgres stores truth and operational state

## Database Design

The v1 integration-ready schema should contain four tables:

- `facts`
- `open_loops`
- `thoughts`
- `interactions`

### `facts`

Purpose:

- runtime read model for personal memory queries
- storage for structured memory writes

Fields:

- `id`
- `user_id`
- `subject`
- `predicate`
- `value`
- `created_at`

### `open_loops`

Purpose:

- runtime read model for active tasks, reminders, followups, and decisions

Fields:

- `id`
- `user_id`
- `title`
- `loop_type`
- `status`
- `horizon`
- `due_at`
- `created_at`
- `updated_at`

### `thoughts`

Purpose:

- append-only memory/event log

Fields:

- `id`
- `user_id`
- `kind`
- `content`
- `source_interaction_id`
- `created_at`

### `interactions`

Purpose:

- store inbound request/response history and runtime decisions

Fields:

- `id`
- `user_id`
- `channel`
- `message`
- `intent`
- `decision`
- `response`
- `created_at`

## Runtime Rules

### `POST /ingest-message`

The endpoint becomes DB-backed and authoritative for the MVP paths.

Supported paths:

- `memory_write`
- `memory_query`
- `open_loop_create`
- `open_loop_query`
- `general_chat`

Behavior:

#### `memory_write`

- classify as `memory_write`
- decide `STORE`
- insert structured row into `facts`
- append row into `thoughts`
- insert row into `interactions`
- return short success response

#### `memory_query`

- classify as `memory_query`
- read from `facts`
- insert row into `interactions`
- return answer or no-answer response

#### `open_loop_create`

- classify as `open_loop_create`
- if sufficient detail exists, insert row into `open_loops`
- append row into `thoughts`
- insert row into `interactions`
- return success response
- otherwise return `CLARIFY` and log interaction only

#### `open_loop_query`

- classify as `open_loop_query`
- read open loops from `open_loops`
- insert row into `interactions`
- return formatted summary

#### `general_chat`

- classify as `general_chat`
- return response without mutating business state
- insert row into `interactions`

### `POST /daily-digest`

This endpoint is intentionally minimal and exists primarily to support Dify `Schedule Trigger`.

Behavior:

- accept `user_id` and `channel`
- query open rows from `open_loops`
- prefer `horizon = now`
- build short digest text
- return a single `response` string

No advanced prioritization is required in this phase.

## API Contract

### `POST /ingest-message`

Request:

```json
{
  "user_id": "user-1",
  "channel": "telegram",
  "message": "I like coffee"
}
```

Success response:

```json
{
  "intent": "memory_write",
  "decision": "STORE",
  "response": "Stored memory."
}
```

Error response:

```json
{
  "error": "bad_request",
  "detail": "message must not be empty"
}
```

### `POST /daily-digest`

Request:

```json
{
  "user_id": "user-1",
  "channel": "telegram"
}
```

Success response:

```json
{
  "response": "Today: call Yaniv"
}
```

Error response:

```json
{
  "error": "internal_error",
  "detail": "could not build digest"
}
```

## Sample Payloads

The system documentation must include concrete examples for:

1. `memory_write`
2. `open_loop_create`
3. `open_loop_query`
4. clarification case
5. `daily_digest`

These examples should show:

- request
- expected response
- expected DB side effect in plain language

## Dify Integration Document

We will add one short integration document that answers exactly:

- which Dify app type to choose
- which nodes to add
- what URL to put in the HTTP node
- what headers to use
- how to map the request body
- how to map `response` from returned JSON into Telegram reply
- how to add a schedule-based digest workflow

### Recommended Dify Setup

For the smallest useful v1:

- choose `Workflow App`

For chat path:

- `Start/Input`
- `HTTP Request`
- `Answer/Reply`

HTTP node configuration:

- method: `POST`
- URL: `http://<lenny-core>/ingest-message`
- header: `Content-Type: application/json`

Body mapping:

```json
{
  "user_id": "{{sys.user_id}}",
  "channel": "telegram",
  "message": "{{input}}"
}
```

Response mapping:

- read `response` from returned JSON
- pass it to reply output

Fallback:

- if HTTP request fails, Dify should return a short fallback message

### Digest Workflow

For daily digest:

- create a separate `Workflow App`, or a separate workflow path
- add `Schedule Trigger`
- add `HTTP Request`
- add `Answer/Reply` or Telegram send step

HTTP node configuration:

- method: `POST`
- URL: `http://<lenny-core>/daily-digest`
- body:

```json
{
  "user_id": "<fixed-user-id>",
  "channel": "telegram"
}
```

## Approaches Considered

### Option 1: Build DB-backed FastAPI and document Dify manually

Pros:

- stable
- fast
- no dependency on Dify export formats
- directly useful

Cons:

- some manual UI setup remains

### Option 2: Build DB-backed FastAPI and also produce workflow export artifacts

Pros:

- less manual Dify setup

Cons:

- more brittle
- tied to Dify version details
- unnecessary for v1

### Option 3: Keep FastAPI mostly in-memory and document Dify first

Pros:

- fastest to document

Cons:

- integration not real
- poor foundation for v1

### Recommendation

Choose Option 1.

## Verification Strategy

Verification should cover:

- schema creation
- DB inserts and reads
- `/ingest-message` writing the right tables
- `/daily-digest` returning formatted data from `open_loops`
- request validation errors
- example payloads staying in sync with runtime behavior

## Open Implementation Choices

These belong in the implementation plan:

- exact DB library choice for runtime access
- sync versus async DB access
- exact table creation path in tests
- exact minimal formatter for open-loop query and digest

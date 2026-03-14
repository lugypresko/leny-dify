# CLI Smoke Client Design

## Goal

Add a very small local CLI client for exercising `POST /ingest-message` without relying on Dify or Telegram.

The CLI should help validate:

- request payload shape
- response shape
- DB side effects through the normal FastAPI path

## Scope

The CLI is intentionally thin.

It should do only four things:

1. accept text from the user
2. build a fixed payload
3. send `POST /ingest-message`
4. print a clear result

It does not need:

- auth
- rich UI
- local history
- advanced commands
- custom parsing logic

## File Shape

Use one file:

- `scripts/lenny_cli.py`

## Modes

The CLI should support exactly two modes:

### Single Message

Example:

```bash
python scripts/lenny_cli.py "I enjoy biking"
```

### Interactive Loop

Example:

```bash
python scripts/lenny_cli.py --interactive
```

In interactive mode:

- each line is sent as a message
- the CLI prints the result
- `exit` or `quit` ends the session

## API Base URL

The CLI should read:

- `API_BASE_URL`

Default:

```text
http://127.0.0.1:8000
```

Requests are sent to:

```text
POST /ingest-message
```

## Payload Shape

The CLI should send a stable, explicit payload.

Recommended v1 payload:

```json
{
  "user_id": "cli:local_user",
  "channel": "cli",
  "message": "I enjoy biking",
  "external_user_id": "cli:local_user",
  "external_chat_id": "cli:session_1",
  "external_message_id": "msg-0001",
  "external_update_id": "upd-0001"
}
```

The external ids are useful for:

- dedupe testing
- traceability
- future debugging

Even though they are not required for non-Telegram traffic, the CLI should still send them.

## API Contract Change

`POST /ingest-message` should return:

- `intent`
- `decision`
- `response`
- `interaction_id`

`interaction_id` should be the ID of the `interactions` row created for the request.

## CLI Output

On success, print:

- `response`
- `verdict`
- `intent` if present
- `interaction_id` if present

Example output:

```text
intent: memory_write
verdict: STORE
interaction_id: 12
response: Stored memory.
```

On failure, print:

- HTTP status code
- full response body if available
- exception details if the request itself fails

## Architecture Fit

The CLI is not a separate business path.

It is only a transport shim over:

```text
CLI -> FastAPI /ingest-message -> Postgres
```

All business behavior remains in the existing runtime.

## Initial Smoke Scenarios

The first three intended CLI checks are:

1. `I enjoy biking`
2. `Do I like biking?`
3. `Remind me to follow up with Yaniv tomorrow`

These should hit the same runtime path as any future external adapter.

## Approaches Considered

### Option 1: One-file thin CLI

Pros:

- minimal
- easy to run
- matches the goal

Cons:

- little extensibility

### Option 2: Subcommand-based CLI

Pros:

- cleaner for long-term growth

Cons:

- unnecessary complexity for v1

### Recommendation

Choose Option 1.

## Open Implementation Details

These belong in the implementation plan:

- exact argument parsing
- exact message/id incrementing strategy in interactive mode
- exact error formatting

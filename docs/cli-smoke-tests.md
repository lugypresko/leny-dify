# CLI Smoke Tests

Purpose: validate the `/ingest-message` path locally without Dify or Telegram.

## Run

Start the API:

```powershell
python -m uvicorn app.main:app --reload
```

Send a single message:

```powershell
python scripts/lenny_cli.py "I enjoy biking"
```

Run interactively:

```powershell
python scripts/lenny_cli.py --interactive
```

Optional override:

```powershell
$env:API_BASE_URL = "http://127.0.0.1:8000"
```

## Payload

The CLI sends:

```json
{
  "user_id": "cli:local_user",
  "channel": "cli",
  "message": "<your message>",
  "external_user_id": "cli:local_user",
  "external_chat_id": "cli:session_1",
  "external_message_id": "msg-0001",
  "external_update_id": "upd-0001"
}
```

## Output

On success the CLI prints:

- `response`
- `verdict`
- `intent`
- `interaction_id`

On failure it prints the HTTP status and response body when available.

## First Smoke Scenarios

Run these in order:

1. `I enjoy biking`
2. `Do I like biking?`
3. `Remind me to follow up with Yaniv tomorrow`

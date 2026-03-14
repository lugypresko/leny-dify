# Telegram Direct Integration Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Connect Telegram directly to the FastAPI runtime with webhook handling, reply sending, external-id dedupe, and real verification criteria before adding Dify to the live path.

**Architecture:** Add a dedicated `POST /telegram/webhook` endpoint that maps Telegram updates into the existing internal runtime flow, persists inbound/outbound interaction records with external identifiers, and sends replies via the Telegram Bot API. Keep `/ingest-message` as the reusable business API so Dify can be layered in later.

**Tech Stack:** Python, FastAPI, Pydantic, pytest, SQLAlchemy, requests or httpx, Telegram Bot API, Postgres/SQLite

---

### Task 1: Extend Interaction Schema For Telegram Traceability

**Files:**
- Modify: `app/db.py`
- Modify: `alembic/versions/20260313_0001_ultra_lean_mvp.py`
- Test: `tests/test_metadata.py`

**Step 1: Write the failing metadata test**

Update `tests/test_metadata.py`:

```python
from app.db import Interaction


def test_interactions_include_telegram_external_fields() -> None:
    columns = set(Interaction.__table__.columns.keys())

    assert {
        "external_update_id",
        "external_message_id",
        "external_chat_id",
        "external_user_id",
        "direction",
        "raw_update_json",
    } <= columns
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_metadata.py -v`
Expected: FAIL because the fields do not exist yet

**Step 3: Implement the schema changes**

Modify `app/db.py`:

- extend `Interaction` with:
  - `external_update_id`
  - `external_message_id`
  - `external_chat_id`
  - `external_user_id`
  - `direction`
  - `raw_update_json`

Modify the initial Alembic migration to match the model.

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_metadata.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/db.py alembic/versions/20260313_0001_ultra_lean_mvp.py tests/test_metadata.py
git commit -m "feat: add telegram external ids to interactions"
```

### Task 2: Add Dedupe Queries And Inbound/Outbound Interaction Logging

**Files:**
- Modify: `app/db.py`
- Test: `tests/test_db_access.py`

**Step 1: Write the failing dedupe tests**

Add to `tests/test_db_access.py`:

```python
from app.db import has_processed_telegram_update, insert_interaction


def test_has_processed_telegram_update_detects_update_id(db_file_path) -> None:
    database_url = f"sqlite:///{db_file_path}"
    create_all(database_url)
    session = create_session(database_url)

    try:
        insert_interaction(
            session,
            user_id="telegram:1",
            channel="telegram",
            message="hi",
            intent="general_chat",
            decision="RESPOND",
            response="hello",
            direction="inbound",
            external_update_id="100",
            external_message_id="10",
            external_chat_id="20",
            external_user_id="1",
            raw_update_json='{"update_id":100}',
        )

        assert has_processed_telegram_update(session, "100", "10", "20") is True
    finally:
        session.close()
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_db_access.py -v`
Expected: FAIL because dedupe helpers are not implemented yet

**Step 3: Implement thin dedupe and logging helpers**

Modify `app/db.py`:

- extend `insert_interaction(...)` to support the new Telegram fields
- add `has_processed_telegram_update(session, external_update_id, external_message_id, external_chat_id)`

Primary rule:

- dedupe on `external_update_id`

Secondary rule:

- dedupe on `external_message_id + external_chat_id`

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_db_access.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/db.py tests/test_db_access.py
git commit -m "feat: add telegram dedupe helpers"
```

### Task 3: Add Telegram Update Parsing And Text-Only Filtering

**Files:**
- Create: `app/telegram.py`
- Test: `tests/test_telegram_mapping.py`

**Step 1: Write the failing parsing tests**

Create `tests/test_telegram_mapping.py`:

```python
from app.telegram import extract_telegram_message


def test_extract_telegram_message_maps_text_update() -> None:
    update = {
        "update_id": 100,
        "message": {
            "message_id": 10,
            "chat": {"id": 20},
            "from": {"id": 30},
            "text": "I like coffee",
        },
    }

    result = extract_telegram_message(update)

    assert result["user_id"] == "telegram:30"
    assert result["message"] == "I like coffee"
    assert result["external_update_id"] == "100"


def test_extract_telegram_message_returns_none_for_non_text_update() -> None:
    update = {
        "update_id": 100,
        "message": {
            "message_id": 10,
            "chat": {"id": 20},
            "from": {"id": 30},
        },
    }

    assert extract_telegram_message(update) is None
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_telegram_mapping.py -v`
Expected: FAIL because the Telegram parser does not exist yet

**Step 3: Implement Telegram mapping**

Create `app/telegram.py` with:

- `extract_telegram_message(update: dict) -> dict | None`

Rules:

- ignore updates without `message.text`
- map internal `user_id` to `telegram:{from.id}`
- expose external ids as strings

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_telegram_mapping.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/telegram.py tests/test_telegram_mapping.py
git commit -m "feat: add telegram ingest mapping"
```

### Task 4: Add Telegram Bot API Client

**Files:**
- Modify: `app/settings.py`
- Modify: `app/telegram.py`
- Test: `tests/test_telegram_client.py`

**Step 1: Write the failing client tests**

Create `tests/test_telegram_client.py`:

```python
from app.telegram import build_send_message_payload


def test_build_send_message_payload_maps_reply() -> None:
    payload = build_send_message_payload(chat_id="20", text="Stored memory.")

    assert payload == {"chat_id": "20", "text": "Stored memory."}
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_telegram_client.py -v`
Expected: FAIL because the Telegram client helper does not exist yet

**Step 3: Implement the minimal client**

Modify `app/settings.py` to include:

- `telegram_bot_token`
- `public_webhook_url`

Modify `app/telegram.py` to add:

- `build_send_message_payload(chat_id, text)`
- `send_telegram_message(...)`
- `set_telegram_webhook(...)`

Keep the network layer minimal and direct.

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_telegram_client.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/settings.py app/telegram.py tests/test_telegram_client.py
git commit -m "feat: add telegram bot api client"
```

### Task 5: Extract Shared Runtime Processing From `/ingest-message`

**Files:**
- Create: `app/runtime.py`
- Modify: `app/main.py`
- Test: `tests/test_ingest_runtime.py`

**Step 1: Write the failing shared-runtime test**

Add to `tests/test_ingest_runtime.py` a case that exercises the internal runtime function directly.

Example:

```python
from app.runtime import process_message


def test_process_message_returns_store_for_memory_write(db_file_path) -> None:
    database_url = f"sqlite:///{db_file_path}"

    result = process_message(
        database_url=database_url,
        user_id="telegram:30",
        channel="telegram",
        message="I like coffee",
    )

    assert result.intent == "memory_write"
    assert result.decision == "STORE"
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ingest_runtime.py -v`
Expected: FAIL because the shared runtime function does not exist yet

**Step 3: Extract the runtime flow**

Create `app/runtime.py` with:

- a single `process_message(...)` function

This function should encapsulate the current `/ingest-message` logic:

- classification
- decision
- fact read/write
- open loop read/write
- thought logging
- interaction logging

Modify `app/main.py` so `/ingest-message` uses `process_message(...)`.

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_ingest_runtime.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/runtime.py app/main.py tests/test_ingest_runtime.py
git commit -m "refactor: extract shared runtime processor"
```

### Task 6: Add `POST /telegram/webhook`

**Files:**
- Modify: `app/main.py`
- Modify: `app/telegram.py`
- Test: `tests/test_telegram_webhook.py`

**Step 1: Write the failing webhook tests**

Create `tests/test_telegram_webhook.py`:

```python
from fastapi.testclient import TestClient

from app.main import app


def test_telegram_webhook_ignores_non_text_update(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    response = client.post(
        "/telegram/webhook",
        json={
            "update_id": 100,
            "message": {
                "message_id": 10,
                "chat": {"id": 20},
                "from": {"id": 30},
            },
        },
    )

    assert response.status_code == 200


def test_telegram_webhook_processes_text_update(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    response = client.post(
        "/telegram/webhook",
        json={
            "update_id": 100,
            "message": {
                "message_id": 10,
                "chat": {"id": 20},
                "from": {"id": 30},
                "text": "I like coffee",
            },
        },
    )

    assert response.status_code == 200
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_telegram_webhook.py -v`
Expected: FAIL because the webhook endpoint does not exist yet

**Step 3: Implement webhook handling**

Modify `app/main.py`:

- add `POST /telegram/webhook`
- parse update with `extract_telegram_message`
- ignore non-text updates cleanly
- check dedupe before processing
- call `process_message(...)`
- send Telegram reply
- write inbound/outbound interactions

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_telegram_webhook.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/main.py app/telegram.py tests/test_telegram_webhook.py
git commit -m "feat: add telegram webhook endpoint"
```

### Task 7: Add Duplicate-Delivery Protection Tests

**Files:**
- Modify: `tests/test_telegram_webhook.py`
- Modify: `app/main.py`

**Step 1: Write the failing dedupe test**

Add to `tests/test_telegram_webhook.py`:

```python
def test_telegram_webhook_dedupes_retry(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)
    payload = {
        "update_id": 100,
        "message": {
            "message_id": 10,
            "chat": {"id": 20},
            "from": {"id": 30},
            "text": "I like coffee",
        },
    }

    first = client.post("/telegram/webhook", json=payload)
    second = client.post("/telegram/webhook", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_telegram_webhook.py -v`
Expected: FAIL because dedupe is not enforced yet

**Step 3: Implement dedupe in webhook path**

Modify the webhook path to:

- check `external_update_id`
- fallback to `external_message_id + external_chat_id`
- skip duplicate processing and skip duplicate send

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_telegram_webhook.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/main.py tests/test_telegram_webhook.py
git commit -m "feat: add telegram webhook dedupe"
```

### Task 8: Add Webhook Setup Helper And Telegram Integration Runbook

**Files:**
- Modify: `docs/dify-integration.md`
- Create: `docs/telegram-integration.md`
- Modify: `README.md`

**Step 1: Document Telegram setup**

Create `docs/telegram-integration.md` with:

- required env vars
- webhook endpoint path
- how to call `setWebhook`
- how `telegram-ingest mapping` works
- how `telegram-send mapping` works
- what counts as “Telegram connected”

**Step 2: Update `README.md`**

Add:

- Telegram env setup
- webhook registration notes
- reminder that Telegram is connected only after real E2E verification

**Step 3: Keep Dify docs future-facing**

Update `docs/dify-integration.md` to say Dify is a later front layer, not the current live path.

**Step 4: Commit**

```bash
git add README.md docs/telegram-integration.md docs/dify-integration.md
git commit -m "docs: add telegram direct integration runbook"
```

### Task 9: Add Real E2E Verification Template

**Files:**
- Create: `docs/plans/2026-03-13-telegram-direct-e2e-checklist.md`

**Step 1: Write the exact E2E checklist**

Document the five required live Telegram scenarios:

1. `memory_write`
2. `memory_query`
3. `open_loop_create` with enough information
4. `open_loop_create` clarification case
5. `open_loop_query`

For each scenario include fields for:

- Telegram input
- Telegram output
- DB side effects
- verdict

**Step 2: Add “do not claim connected before this is filled” rule**

Explicitly state that Telegram is not considered connected until this checklist is completed with real results.

**Step 3: Commit**

```bash
git add docs/plans/2026-03-13-telegram-direct-e2e-checklist.md
git commit -m "docs: add telegram e2e verification checklist"
```

### Task 10: Final Local Verification Before Live Telegram Testing

**Files:**
- Create: `docs/plans/2026-03-13-telegram-direct-integration-verification.md`

**Step 1: Run focused tests**

Run:

```bash
python -m pytest tests/test_metadata.py -v
python -m pytest tests/test_db_access.py -v
python -m pytest tests/test_telegram_mapping.py -v
python -m pytest tests/test_telegram_client.py -v
python -m pytest tests/test_telegram_webhook.py -v
```

Expected: PASS

**Step 2: Run full test suite**

Run:

```bash
python -m pytest -q
```

Expected: PASS

**Step 3: Record the result**

Create `docs/plans/2026-03-13-telegram-direct-integration-verification.md` with:

- commands run
- pass/fail
- known limits
- note that live Telegram E2E still must be completed separately

**Step 4: Commit**

```bash
git add docs/plans/2026-03-13-telegram-direct-integration-verification.md
git commit -m "test: record telegram direct integration verification"
```

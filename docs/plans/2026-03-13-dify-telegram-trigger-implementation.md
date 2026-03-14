# Dify Telegram Trigger Integration Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Adapt the FastAPI core so Telegram events come through the Dify Telegram Trigger plugin into `/ingest-message`, while keeping Dify as an adapter only and FastAPI as the sole owner of dedupe and DB state.

**Architecture:** Expand `/ingest-message` to accept Telegram transport metadata, validate those fields for Telegram requests, and keep dedupe in the FastAPI runtime. Remove Telegram-webhook-specific assumptions from the live architecture docs, and add an exact Dify workflow mapping plus a real E2E checklist for Dify-triggered Telegram flows.

**Tech Stack:** Python, FastAPI, Pydantic, pytest, SQLAlchemy, Dify Workflow, Telegram Trigger plugin

---

### Task 1: Extend The Ingest Request Schema With External Telegram IDs

**Files:**
- Modify: `app/schemas.py`
- Test: `tests/test_ingest_contract.py`

**Step 1: Write the failing schema expectation**

Update `tests/test_ingest_contract.py`:

```python
from app.schemas import IngestMessageRequest


def test_ingest_request_accepts_external_ids() -> None:
    payload = IngestMessageRequest(
        user_id="telegram:30",
        channel="telegram",
        message="I like coffee",
        external_update_id="100",
        external_message_id="10",
        external_chat_id="20",
        external_user_id="30",
    )

    assert payload.external_update_id == "100"
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ingest_contract.py -v`
Expected: FAIL because the schema does not expose these fields yet

**Step 3: Implement the expanded schema**

Modify `app/schemas.py`:

- add optional fields to `IngestMessageRequest`:
  - `external_update_id`
  - `external_message_id`
  - `external_chat_id`
  - `external_user_id`

Keep them optional at the schema level; channel-specific requiredness will be enforced separately.

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_ingest_contract.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/schemas.py tests/test_ingest_contract.py
git commit -m "feat: extend ingest schema with external telegram ids"
```

### Task 2: Add Telegram-Specific Request Validation

**Files:**
- Create: `app/validation.py`
- Modify: `app/main.py`
- Test: `tests/test_ingest_errors.py`

**Step 1: Write the failing validation tests**

Add to `tests/test_ingest_errors.py`:

```python
def test_ingest_rejects_telegram_requests_without_external_ids() -> None:
    client = TestClient(app)

    response = client.post(
        "/ingest-message",
        json={
            "user_id": "telegram:30",
            "channel": "telegram",
            "message": "I like coffee",
        },
    )

    assert response.status_code == 400
    assert response.json()["error"] == "bad_request"
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ingest_errors.py -v`
Expected: FAIL because missing Telegram metadata is not rejected yet

**Step 3: Implement channel-specific validation**

Create `app/validation.py` with a helper like:

- `validate_ingest_request(payload) -> None`

Rules:

- if `channel == "telegram"`, require all four external ids
- raise a controlled application error or return stable error JSON

Modify `app/main.py` to apply this validation before processing.

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_ingest_errors.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/validation.py app/main.py tests/test_ingest_errors.py
git commit -m "feat: validate telegram transport metadata"
```

### Task 3: Route External IDs Through The Shared Runtime Processor

**Files:**
- Modify: `app/runtime.py`
- Modify: `app/main.py`
- Test: `tests/test_ingest_runtime.py`

**Step 1: Write the failing runtime propagation test**

Add to `tests/test_ingest_runtime.py` a case that ensures Telegram metadata is accepted through `/ingest-message`:

```python
def test_ingest_message_accepts_telegram_external_ids(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)

    response = client.post(
        "/ingest-message",
        json={
            "user_id": "telegram:30",
            "channel": "telegram",
            "message": "I like coffee",
            "external_update_id": "100",
            "external_message_id": "10",
            "external_chat_id": "20",
            "external_user_id": "30",
        },
    )

    assert response.status_code == 200
    assert response.json()["decision"] == "STORE"
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ingest_runtime.py -v`
Expected: FAIL because `/ingest-message` does not pass through the external ids fully yet

**Step 3: Pass external ids through the shared runtime**

Modify `app/main.py` so `/ingest-message` forwards:

- `external_update_id`
- `external_message_id`
- `external_chat_id`
- `external_user_id`

into `process_message(...)`.

Modify `app/runtime.py` only as needed to keep those values flowing into `interactions`.

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_ingest_runtime.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/main.py app/runtime.py tests/test_ingest_runtime.py
git commit -m "feat: thread telegram external ids through ingest runtime"
```

### Task 4: Enforce Dedupe Through `/ingest-message` For Telegram Calls

**Files:**
- Modify: `app/runtime.py`
- Modify: `tests/test_ingest_runtime.py`

**Step 1: Write the failing dedupe-through-ingest test**

Add to `tests/test_ingest_runtime.py`:

```python
def test_ingest_message_dedupes_telegram_retry(monkeypatch, db_file_path) -> None:
    monkeypatch.setenv("LENNY_DATABASE_URL", f"sqlite:///{db_file_path}")
    client = TestClient(app)
    payload = {
        "user_id": "telegram:30",
        "channel": "telegram",
        "message": "I like coffee",
        "external_update_id": "100",
        "external_message_id": "10",
        "external_chat_id": "20",
        "external_user_id": "30",
    }

    first = client.post("/ingest-message", json=payload)
    second = client.post("/ingest-message", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ingest_runtime.py -v`
Expected: FAIL because `/ingest-message` does not dedupe Telegram retries yet

**Step 3: Implement dedupe in the shared runtime path**

Modify `app/runtime.py`:

- if external ids are present for Telegram traffic, check dedupe before any side effect
- return a stable no-op result for duplicates

Keep dedupe in `FastAPI`, not in Dify.

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_ingest_runtime.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/runtime.py tests/test_ingest_runtime.py
git commit -m "feat: dedupe telegram retries in ingest runtime"
```

### Task 5: Mark Telegram Webhook Path As Non-Live Or Remove It

**Files:**
- Modify: `app/main.py`
- Test: `tests/test_telegram_webhook.py`

**Step 1: Decide the local status of the webhook path**

Keep one of these minimal options:

- retain `/telegram/webhook` only for local/testing fallback and label it as non-live
- or remove it entirely if it will create confusion

Recommendation:

- keep it, but clearly non-live and not part of the current production architecture

**Step 2: Write the failing expectation**

Update `tests/test_telegram_webhook.py` to reflect the chosen status, for example:

```python
def test_telegram_webhook_remains_local_only() -> None:
    assert True
```

If keeping the endpoint, make sure tests still pass without contradicting the new architecture docs.

**Step 3: Update implementation**

Modify `app/main.py` comments or behavior so the endpoint is clearly not the primary production path anymore.

**Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_telegram_webhook.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/main.py tests/test_telegram_webhook.py
git commit -m "refactor: mark direct telegram webhook as non-live path"
```

### Task 6: Rewrite The Dify Integration Guide For Telegram Trigger

**Files:**
- Modify: `docs/dify-integration.md`
- Modify: `README.md`

**Step 1: Replace the old generic Dify notes with the new live path**

Document:

- App type: `Workflow App`
- Trigger: official `Telegram Trigger`
- `HTTP Request` node
- `Answer/Reply` node

**Step 2: Add the exact HTTP body mapping**

Include:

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

Also document that Dify must not do dedupe or business logic.

**Step 3: Update `README.md`**

State that the intended live architecture is now:

- `Telegram -> Dify Telegram Trigger -> /ingest-message -> Postgres`

**Step 4: Run a docs consistency check**

Run:

```bash
python -m pytest tests/test_ingest_runtime.py tests/test_ingest_errors.py -v
```

Expected: PASS and docs match the real API contract

**Step 5: Commit**

```bash
git add docs/dify-integration.md README.md
git commit -m "docs: define dify telegram trigger integration"
```

### Task 7: Add A Dify-Driven E2E Verification Template

**Files:**
- Create: `docs/plans/2026-03-13-dify-telegram-trigger-e2e-checklist.md`

**Step 1: Write the exact checklist**

Document the five required Dify-triggered Telegram scenarios:

1. `memory_write`
2. `memory_query`
3. `open_loop_create`
4. clarification case
5. `open_loop_query`

For each scenario, include fields for:

- Telegram input
- Dify HTTP payload
- FastAPI response
- DB side effects
- Telegram output
- verdict

**Step 2: Add the gating rule**

Explicitly state:

- do not claim `Telegram via Dify connected` until this checklist is filled with real results

**Step 3: Commit**

```bash
git add docs/plans/2026-03-13-dify-telegram-trigger-e2e-checklist.md
git commit -m "docs: add dify telegram trigger e2e checklist"
```

### Task 8: Final Verification

**Files:**
- Create: `docs/plans/2026-03-13-dify-telegram-trigger-verification.md`

**Step 1: Run focused verification**

Run:

```bash
python -m pytest tests/test_ingest_contract.py -v
python -m pytest tests/test_ingest_errors.py -v
python -m pytest tests/test_ingest_runtime.py -v
python -m pytest tests/test_db_access.py -v
```

Expected: PASS

**Step 2: Run full test suite**

Run:

```bash
python -m pytest -q
```

Expected: PASS

**Step 3: Record verification**

Create `docs/plans/2026-03-13-dify-telegram-trigger-verification.md` with:

- commands run
- pass/fail
- known limits
- note that real Dify-triggered Telegram E2E is still pending

**Step 4: Commit**

```bash
git add docs/plans/2026-03-13-dify-telegram-trigger-verification.md
git commit -m "test: record dify telegram trigger verification"
```

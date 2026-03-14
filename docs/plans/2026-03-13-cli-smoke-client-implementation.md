# CLI Smoke Client Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add a one-file local CLI for exercising `POST /ingest-message`, and extend the API response so it returns `interaction_id`.

**Architecture:** Keep the existing FastAPI runtime unchanged in behavior, but expose the created `interactions` row ID in the response contract. Add a tiny CLI in `scripts/` that builds a fixed payload, posts to `/ingest-message`, prints the response clearly, and supports both single-shot and interactive modes.

**Tech Stack:** Python, FastAPI, requests or httpx, argparse, pytest

---

### Task 1: Add `interaction_id` To The API Contract

**Files:**
- Modify: `app/schemas.py`
- Test: `tests/test_ingest_contract.py`

**Step 1: Write the failing contract test**

Add to `tests/test_ingest_contract.py`:

```python
def test_ingest_response_includes_interaction_id() -> None:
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
    assert "interaction_id" in response.json()
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ingest_contract.py -v`
Expected: FAIL because `interaction_id` is not in the response schema yet

**Step 3: Implement the schema change**

Modify `app/schemas.py`:

- add `interaction_id: int | None = None` to `IngestMessageResponse`

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_ingest_contract.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/schemas.py tests/test_ingest_contract.py
git commit -m "feat: expose interaction id in ingest response"
```

### Task 2: Return `interaction_id` From The Shared Runtime

**Files:**
- Modify: `app/runtime.py`
- Modify: `app/main.py`
- Test: `tests/test_ingest_runtime.py`

**Step 1: Write the failing runtime test**

Add to `tests/test_ingest_runtime.py`:

```python
def test_process_message_returns_interaction_id(db_file_path) -> None:
    database_url = f"sqlite:///{db_file_path}"

    result = process_message(
        database_url=database_url,
        user_id="cli:local_user",
        channel="cli",
        message="I enjoy biking",
    )

    assert result.interaction_id is not None
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ingest_runtime.py -v`
Expected: FAIL because the runtime result does not expose `interaction_id` yet

**Step 3: Implement the runtime change**

Modify `app/runtime.py`:

- extend `RuntimeResult` with `interaction_id`
- capture the result of `insert_interaction(...)`
- return its `id`

Modify `app/main.py`:

- include `interaction_id` in `IngestMessageResponse`

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_ingest_runtime.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/runtime.py app/main.py tests/test_ingest_runtime.py
git commit -m "feat: return interaction id from runtime"
```

### Task 3: Add The Thin CLI File

**Files:**
- Create: `scripts/lenny_cli.py`
- Test: `tests/test_cli_payload.py`

**Step 1: Write the failing CLI payload test**

Create `tests/test_cli_payload.py`:

```python
from scripts.lenny_cli import build_payload


def test_build_payload_uses_cli_defaults() -> None:
    payload = build_payload("I enjoy biking", 1)

    assert payload["user_id"] == "cli:local_user"
    assert payload["channel"] == "cli"
    assert payload["message"] == "I enjoy biking"
    assert payload["external_message_id"] == "msg-0001"
    assert payload["external_update_id"] == "upd-0001"
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_cli_payload.py -v`
Expected: FAIL because the CLI file does not exist yet

**Step 3: Implement the payload builder**

Create `scripts/lenny_cli.py` with:

- `build_payload(message: str, sequence: int) -> dict`
- fixed values:
  - `user_id = cli:local_user`
  - `channel = cli`
  - `external_user_id = cli:local_user`
  - `external_chat_id = cli:session_1`
- generated ids:
  - `external_message_id = msg-XXXX`
  - `external_update_id = upd-XXXX`

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_cli_payload.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add scripts/lenny_cli.py tests/test_cli_payload.py
git commit -m "feat: add cli payload builder"
```

### Task 4: Add Single-Message Send Mode

**Files:**
- Modify: `scripts/lenny_cli.py`
- Test: `tests/test_cli_output.py`

**Step 1: Write the failing CLI output test**

Create `tests/test_cli_output.py`:

```python
from scripts.lenny_cli import format_success_output


def test_format_success_output_includes_interaction_id() -> None:
    output = format_success_output(
        {
            "intent": "memory_write",
            "decision": "STORE",
            "response": "Stored memory.",
            "interaction_id": 12,
        }
    )

    assert "intent: memory_write" in output
    assert "verdict: STORE" in output
    assert "interaction_id: 12" in output
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_cli_output.py -v`
Expected: FAIL because formatting logic does not exist yet

**Step 3: Implement single-message request mode**

Modify `scripts/lenny_cli.py` to add:

- `API_BASE_URL` support with default `http://127.0.0.1:8000`
- `format_success_output(response_json)`
- `send_message(base_url, payload)`
- main entrypoint for:

```bash
python scripts/lenny_cli.py "I enjoy biking"
```

On success print:

- `intent`
- `verdict`
- `interaction_id`
- `response`

On failure print:

- status code
- body
- exception if relevant

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_cli_output.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add scripts/lenny_cli.py tests/test_cli_output.py
git commit -m "feat: add single-shot cli mode"
```

### Task 5: Add Interactive Loop Mode

**Files:**
- Modify: `scripts/lenny_cli.py`
- Test: `tests/test_cli_interactive.py`

**Step 1: Write the failing interactive test**

Create `tests/test_cli_interactive.py`:

```python
from scripts.lenny_cli import should_exit


def test_should_exit_matches_quit_commands() -> None:
    assert should_exit("exit") is True
    assert should_exit("quit") is True
    assert should_exit("hello") is False
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_cli_interactive.py -v`
Expected: FAIL because the helper does not exist yet

**Step 3: Implement interactive loop**

Modify `scripts/lenny_cli.py` to add:

- `--interactive`
- `should_exit(text)`
- loop that:
  - reads input
  - increments sequence ids
  - sends request
  - prints output
  - exits on `exit` or `quit`

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_cli_interactive.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add scripts/lenny_cli.py tests/test_cli_interactive.py
git commit -m "feat: add interactive cli mode"
```

### Task 6: Add CLI Runbook And Smoke Scenarios

**Files:**
- Modify: `README.md`
- Create: `docs/cli-smoke-tests.md`

**Step 1: Document CLI usage**

Add to `README.md`:

- how to run single-shot mode
- how to run interactive mode
- `API_BASE_URL` default and override

**Step 2: Add smoke test doc**

Create `docs/cli-smoke-tests.md` with the first three manual scenarios:

1. `I enjoy biking`
2. `Do I like biking?`
3. `Remind me to follow up with Yaniv tomorrow`

For each, list:

- command
- expected response
- expected DB effect

**Step 3: Verify docs against code**

Run:

```bash
python -m pytest tests/test_cli_payload.py tests/test_cli_output.py tests/test_cli_interactive.py -v
```

Expected: PASS

**Step 4: Commit**

```bash
git add README.md docs/cli-smoke-tests.md
git commit -m "docs: add cli smoke runbook"
```

### Task 7: Final Verification

**Files:**
- Create: `docs/plans/2026-03-13-cli-smoke-client-verification.md`

**Step 1: Run focused verification**

Run:

```bash
python -m pytest tests/test_ingest_contract.py tests/test_ingest_runtime.py tests/test_cli_payload.py tests/test_cli_output.py tests/test_cli_interactive.py -v
```

Expected: PASS

**Step 2: Run full verification**

Run:

```bash
python -m pytest -q
```

Expected: PASS

**Step 3: Record verification**

Create `docs/plans/2026-03-13-cli-smoke-client-verification.md` with:

- commands run
- pass/fail
- known limits

**Step 4: Commit**

```bash
git add docs/plans/2026-03-13-cli-smoke-client-verification.md
git commit -m "test: record cli smoke client verification"
```

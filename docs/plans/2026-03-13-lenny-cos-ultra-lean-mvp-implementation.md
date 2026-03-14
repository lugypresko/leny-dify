# Lenny COS Ultra-Lean MVP Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build the smallest useful `FastAPI` Lenny COS MVP in `lenny defy/` with one ingest endpoint, minimal Postgres tables, and high-reuse behavior adapted from `openmemory/`.

**Architecture:** Keep the MVP flat and narrow: `FastAPI` with `/health` and `/ingest-message`, a small set of modules for `intents`, `decisions`, `facts`, `open_loops`, `thoughts`, and one thin DB layer. Runtime reads come from `facts` and `open_loops`, while `thoughts` remains append-only and never becomes the live query store.

**Tech Stack:** Python, FastAPI, Pydantic, pytest, Postgres, SQLAlchemy or SQLModel, Alembic, httpx/TestClient

---

### Task 1: Bootstrap The Lean FastAPI App

**Files:**
- Create: `app/__init__.py`
- Create: `app/main.py`
- Create: `pyproject.toml`
- Create: `tests/__init__.py`
- Create: `tests/test_app_smoke.py`
- Create: `README.md`

**Step 1: Write the failing smoke test**

Create `tests/test_app_smoke.py`:

```python
from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint_exists() -> None:
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_app_smoke.py -v`
Expected: FAIL because `app.main` does not exist yet

**Step 3: Write minimal bootstrap**

Create `app/main.py`:

```python
from fastapi import FastAPI

app = FastAPI(title="Lenny COS MVP")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

Create `pyproject.toml`:

```toml
[project]
name = "lenny-cos-mvp"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
  "fastapi",
  "pydantic>=2",
  "uvicorn",
]

[project.optional-dependencies]
dev = [
  "pytest",
  "httpx",
]

[tool.pytest.ini_options]
testpaths = ["tests"]
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_app_smoke.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add pyproject.toml README.md app tests
git commit -m "feat: bootstrap ultra-lean fastapi app"
```

### Task 2: Add A Minimal Ingest Contract

**Files:**
- Create: `app/schemas.py`
- Modify: `app/main.py`
- Test: `tests/test_ingest_contract.py`

**Step 1: Write the failing ingest contract test**

Create `tests/test_ingest_contract.py`:

```python
from fastapi.testclient import TestClient

from app.main import app


def test_ingest_message_contract_exists() -> None:
    client = TestClient(app)

    response = client.post(
        "/ingest-message",
        json={
            "user_id": "user-1",
            "channel": "telegram",
            "message": "I like coffee",
        },
    )

    assert response.status_code == 200
    assert set(response.json().keys()) == {"intent", "decision", "response"}
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_ingest_contract.py -v`
Expected: FAIL because `/ingest-message` does not exist yet

**Step 3: Add minimal request and response schemas**

Create `app/schemas.py`:

```python
from pydantic import BaseModel, Field


class IngestMessageRequest(BaseModel):
    user_id: str
    channel: str
    message: str = Field(min_length=1)


class IngestMessageResponse(BaseModel):
    intent: str
    decision: str
    response: str
```

Modify `app/main.py`:

```python
from app.schemas import IngestMessageRequest, IngestMessageResponse


@app.post("/ingest-message", response_model=IngestMessageResponse)
def ingest_message(payload: IngestMessageRequest) -> IngestMessageResponse:
    return IngestMessageResponse(
        intent="general_chat",
        decision="RESPOND",
        response="Not implemented yet.",
    )
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_ingest_contract.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/schemas.py app/main.py tests/test_ingest_contract.py
git commit -m "feat: add minimal ingest contract"
```

### Task 3: Port The Four MVP Intents

**Files:**
- Inspect: `../openmemory/supabase/functions/telegram-bot/routing.ts`
- Create: `app/intents.py`
- Test: `tests/test_intents.py`

**Step 1: Write the failing intent tests**

Create `tests/test_intents.py`:

```python
from app.intents import classify_intent


def test_classify_memory_write() -> None:
    assert classify_intent("I like coffee") == "memory_write"


def test_classify_memory_query() -> None:
    assert classify_intent("What do I like to drink?") == "memory_query"


def test_classify_open_loop_create() -> None:
    assert classify_intent("Remind me to call Yaniv tomorrow") == "open_loop_create"


def test_classify_general_chat() -> None:
    assert classify_intent("Tell me a joke") == "general_chat"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_intents.py -v`
Expected: FAIL because classifier does not exist yet

**Step 3: Implement the lean classifier**

Create `app/intents.py`:

```python
import re
from typing import Literal

Intent = Literal["memory_write", "memory_query", "open_loop_create", "general_chat"]

QUESTION_PREFIXES = re.compile(r"^(what|when|where|who|how|do i|did i|am i)\b", re.IGNORECASE)


def classify_intent(message: str) -> Intent:
    normalized = message.strip()
    lowered = normalized.lower()

    if lowered.startswith("remind me") or lowered.startswith("follow up"):
        return "open_loop_create"

    if lowered.startswith("i like") or lowered.startswith("i prefer") or lowered.startswith("my favorite"):
        return "memory_write"

    if "?" in normalized or QUESTION_PREFIXES.search(lowered):
        return "memory_query"

    return "general_chat"
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_intents.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/intents.py tests/test_intents.py
git commit -m "feat: add lean mvp intent classifier"
```

### Task 4: Add The Minimal Decision Engine

**Files:**
- Create: `app/decisions.py`
- Test: `tests/test_decisions.py`

**Step 1: Write the failing decision tests**

Create `tests/test_decisions.py`:

```python
from app.decisions import decide


def test_memory_write_returns_store() -> None:
    assert decide("memory_write", "I like coffee") == "STORE"


def test_open_loop_create_without_time_returns_clarify() -> None:
    assert decide("open_loop_create", "Remind me to call Yaniv") == "CLARIFY"


def test_open_loop_create_with_time_returns_execute() -> None:
    assert decide("open_loop_create", "Remind me to call Yaniv tomorrow") == "EXECUTE"


def test_general_chat_returns_respond() -> None:
    assert decide("general_chat", "Tell me a joke") == "RESPOND"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_decisions.py -v`
Expected: FAIL because decision engine does not exist yet

**Step 3: Implement the lean decision engine**

Create `app/decisions.py`:

```python
from typing import Literal

from app.intents import Intent

Decision = Literal["EXECUTE", "CLARIFY", "STORE", "RESPOND"]


def decide(intent: Intent, message: str) -> Decision:
    lowered = message.lower()

    if intent == "memory_write":
        return "STORE"
    if intent == "open_loop_create":
        if any(token in lowered for token in ("tomorrow", "today", "at ", "on ", "next ")):
            return "EXECUTE"
        return "CLARIFY"
    return "RESPOND"
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_decisions.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/decisions.py tests/test_decisions.py
git commit -m "feat: add lean decision engine"
```

### Task 5: Add Minimal Facts, Open Loops, Thoughts, And Interactions Models

**Files:**
- Create: `app/db.py`
- Test: `tests/test_db_models.py`

**Step 1: Write the failing model test**

Create `tests/test_db_models.py`:

```python
from app.db import build_open_loop_record


def test_decision_is_an_open_loop_type() -> None:
    loop = build_open_loop_record(
        user_id="user-1",
        title="Choose CRM",
        loop_type="decision",
        due_at=None,
    )

    assert loop["loop_type"] == "decision"
    assert loop["status"] == "open"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_db_models.py -v`
Expected: FAIL because DB helpers do not exist yet

**Step 3: Implement the thin DB module**

Create `app/db.py` with:

- lightweight Pydantic records or typed dicts for:
  - `facts`
  - `open_loops`
  - `thoughts`
  - `interactions`
- helper constructors:
  - `build_fact_record`
  - `build_open_loop_record`
  - `build_thought_record`
  - `build_interaction_record`

Keep the module flat and avoid a repository layer in MVP.

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_db_models.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/db.py tests/test_db_models.py
git commit -m "feat: add lean db records"
```

### Task 6: Port A Minimal Facts-First Resolver

**Files:**
- Inspect: `../openmemory/supabase/functions/query-thoughts/facts-first.ts`
- Create: `app/facts.py`
- Test: `tests/test_facts.py`

**Step 1: Write the failing facts tests**

Create `tests/test_facts.py`:

```python
from app.db import build_fact_record
from app.facts import resolve_fact_answer


def test_resolve_fact_answer_returns_matching_value() -> None:
    facts = [
        build_fact_record(
            user_id="user-1",
            subject="user",
            predicate="likes_drink",
            value="coffee",
        )
    ]

    assert resolve_fact_answer("What do I like to drink?", facts) == "coffee"


def test_resolve_fact_answer_returns_none_for_unknown() -> None:
    assert resolve_fact_answer("Do I like sushi?", []) is None
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_facts.py -v`
Expected: FAIL because facts resolver does not exist yet

**Step 3: Implement the minimal facts resolver**

Create `app/facts.py` with:

- supported self-memory query detection
- basic predicate matching for preference/fact lookups
- strict `None` on no answer

Do not build a full context assembler in MVP.

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_facts.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/facts.py tests/test_facts.py
git commit -m "feat: add lean facts-first resolver"
```

### Task 7: Add Lean Open Loop And Thoughts Helpers

**Files:**
- Create: `app/open_loops.py`
- Create: `app/thoughts.py`
- Test: `tests/test_open_loops.py`
- Test: `tests/test_thoughts.py`

**Step 1: Write the failing tests**

Create `tests/test_open_loops.py`:

```python
from app.open_loops import choose_horizon


def test_choose_horizon_returns_now_for_due_items() -> None:
    assert choose_horizon("2026-03-14T09:00:00Z") == "now"


def test_choose_horizon_returns_next_without_due_date() -> None:
    assert choose_horizon(None) == "next"
```

Create `tests/test_thoughts.py`:

```python
from app.thoughts import create_thought_entry


def test_create_thought_entry_is_append_only_shape() -> None:
    thought = create_thought_entry(
        user_id="user-1",
        kind="memory_write",
        content="I like coffee",
        source_interaction_id="interaction-1",
    )

    assert thought["kind"] == "memory_write"
    assert thought["content"] == "I like coffee"
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_open_loops.py tests/test_thoughts.py -v`
Expected: FAIL because the helpers do not exist yet

**Step 3: Implement the helpers**

Create `app/open_loops.py` with:

- `choose_horizon`
- `create_open_loop_entry`

Create `app/thoughts.py` with:

- `create_thought_entry`

Keep these helpers flat and stateless.

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_open_loops.py tests/test_thoughts.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/open_loops.py app/thoughts.py tests/test_open_loops.py tests/test_thoughts.py
git commit -m "feat: add lean open loop and thoughts helpers"
```

### Task 8: Wire `/ingest-message` To The MVP Runtime Flow

**Files:**
- Modify: `app/main.py`
- Test: `tests/test_ingest_runtime.py`

**Step 1: Write the failing runtime tests**

Create `tests/test_ingest_runtime.py`:

```python
from fastapi.testclient import TestClient

from app.main import app


def test_ingest_message_returns_store_for_memory_write() -> None:
    client = TestClient(app)

    response = client.post(
        "/ingest-message",
        json={
            "user_id": "user-1",
            "channel": "telegram",
            "message": "I like coffee",
        },
    )

    assert response.status_code == 200
    assert response.json()["intent"] == "memory_write"
    assert response.json()["decision"] == "STORE"


def test_ingest_message_returns_clarify_for_open_loop_without_time() -> None:
    client = TestClient(app)

    response = client.post(
        "/ingest-message",
        json={
            "user_id": "user-1",
            "channel": "telegram",
            "message": "Remind me to call Yaniv",
        },
    )

    assert response.status_code == 200
    assert response.json()["intent"] == "open_loop_create"
    assert response.json()["decision"] == "CLARIFY"
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_ingest_runtime.py -v`
Expected: FAIL because the endpoint still returns stubbed values

**Step 3: Implement the runtime flow**

Modify `app/main.py` so `/ingest-message`:

- classifies the message
- decides the outcome
- returns a minimal text response
- optionally constructs in-memory record payloads for `facts`, `open_loops`, `thoughts`, and `interactions`

Do not add real DB writes in this step if they increase scope.

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_ingest_runtime.py tests/test_ingest_contract.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/main.py tests/test_ingest_runtime.py
git commit -m "feat: wire lean ingest runtime"
```

### Task 9: Add Minimal Real Database Schema

**Files:**
- Create: `alembic.ini`
- Create: `alembic/env.py`
- Create: `alembic/versions/20260313_0001_ultra_lean_mvp.py`
- Modify: `app/db.py`
- Test: `tests/test_metadata.py`

**Step 1: Write the failing metadata test**

Create `tests/test_metadata.py`:

```python
from app.db import TABLE_NAMES


def test_mvp_table_names_are_defined() -> None:
    assert TABLE_NAMES == {"facts", "open_loops", "thoughts", "interactions"}
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_metadata.py -v`
Expected: FAIL because migration metadata is not defined yet

**Step 3: Add the minimal schema**

Define only these MVP tables:

- `facts`
- `open_loops`
- `thoughts`
- `interactions`

Do not add `entities` or `execution_logs` yet.

Add `TABLE_NAMES` in `app/db.py` so the application and tests share one definition.

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_metadata.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add alembic.ini alembic app/db.py tests/test_metadata.py
git commit -m "feat: add ultra-lean mvp schema"
```

### Task 10: Add Minimal Runbook And Integration Notes

**Files:**
- Modify: `README.md`
- Create: `docs/dify-integration.md`
- Create: `docs/plans/2026-03-13-lenny-cos-ultra-lean-mvp-verification.md`

**Step 1: Write the runbook**

Document in `README.md`:

- how to install dependencies
- how to run the app
- how to run tests
- what the MVP includes
- what is intentionally deferred

**Step 2: Write minimal Dify integration notes**

Create `docs/dify-integration.md` covering:

- `POST /ingest-message` request and response
- the fact that Dify remains external
- the fact that Telegram can remain behind Dify for MVP

**Step 3: Verify the MVP**

Run:

```bash
pytest -q
```

Expected: PASS

Record the commands and result in `docs/plans/2026-03-13-lenny-cos-ultra-lean-mvp-verification.md`.

**Step 4: Commit**

```bash
git add README.md docs/dify-integration.md docs/plans/2026-03-13-lenny-cos-ultra-lean-mvp-verification.md
git commit -m "docs: add ultra-lean mvp runbook and verification"
```

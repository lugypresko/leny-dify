# Lenny COS FastAPI Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a new `FastAPI`-based Lenny COS runtime in `lenny defy/` that reuses and adapts core behavior from `openmemory/`, with `Thoughts` as append-only logging and structured Postgres read models for runtime state.

**Architecture:** Create a clean `FastAPI` project skeleton under `lenny defy/`, then port behavior domain-by-domain from `openmemory/` into new `intents`, `facts`, `open_loops`, `thoughts`, and `decisions` modules. Keep `Dify` and Telegram as thin adapters that call a stable HTTP API, and keep runtime reads on structured tables rather than `thoughts`.

**Tech Stack:** Python, FastAPI, Pydantic, pytest, Postgres, SQLAlchemy or SQLModel, Alembic, httpx/TestClient

---

### Task 1: Create The New FastAPI Project Skeleton

**Files:**
- Create: `app/__init__.py`
- Create: `app/main.py`
- Create: `app/api/__init__.py`
- Create: `app/api/routes/__init__.py`
- Create: `app/core/__init__.py`
- Create: `app/db/__init__.py`
- Create: `app/domains/__init__.py`
- Create: `app/domains/intents/__init__.py`
- Create: `app/domains/decisions/__init__.py`
- Create: `app/domains/context/__init__.py`
- Create: `app/domains/open_loops/__init__.py`
- Create: `app/domains/thoughts/__init__.py`
- Create: `app/domains/facts/__init__.py`
- Create: `app/schemas/__init__.py`
- Create: `tests/__init__.py`
- Create: `tests/conftest.py`
- Create: `pyproject.toml`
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
Expected: FAIL with import error because `app.main` does not exist yet

**Step 3: Write minimal FastAPI bootstrap**

Create `app/main.py`:

```python
from fastapi import FastAPI

app = FastAPI(title="Lenny COS")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

Create `pyproject.toml` with minimal dependencies:

```toml
[project]
name = "lenny-cos"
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
git commit -m "feat: bootstrap fastapi project skeleton"
```

### Task 2: Define Core Request And Response Schemas

**Files:**
- Create: `app/schemas/ingest.py`
- Modify: `app/main.py`
- Test: `tests/schemas/test_ingest_schema.py`
- Test: `tests/api/test_health_and_ingest_contract.py`

**Step 1: Write the failing schema tests**

Create `tests/schemas/test_ingest_schema.py`:

```python
import pytest
from pydantic import ValidationError

from app.schemas.ingest import IngestMessageRequest


def test_ingest_message_request_accepts_required_fields() -> None:
    payload = IngestMessageRequest(
        user_id="user-1",
        channel="telegram",
        message="Remind me to call Yaniv tomorrow",
    )

    assert payload.user_id == "user-1"


def test_ingest_message_request_rejects_empty_message() -> None:
    with pytest.raises(ValidationError):
        IngestMessageRequest(
            user_id="user-1",
            channel="telegram",
            message="",
        )
```

Create `tests/api/test_health_and_ingest_contract.py`:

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
    body = response.json()
    assert set(body.keys()) == {"intent", "decision", "response"}
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/schemas/test_ingest_schema.py tests/api/test_health_and_ingest_contract.py -v`
Expected: FAIL because schema and endpoint do not exist yet

**Step 3: Implement minimal schema and endpoint contract**

Create `app/schemas/ingest.py`:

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

Modify `app/main.py` to add:

```python
from app.schemas.ingest import IngestMessageRequest, IngestMessageResponse


@app.post("/ingest-message", response_model=IngestMessageResponse)
def ingest_message(payload: IngestMessageRequest) -> IngestMessageResponse:
    return IngestMessageResponse(
        intent="general_chat",
        decision="RESPOND",
        response="Not implemented yet.",
    )
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/schemas/test_ingest_schema.py tests/api/test_health_and_ingest_contract.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/schemas/ingest.py app/main.py tests/schemas tests/api
git commit -m "feat: add ingest request and response contract"
```

### Task 3: Port Intent Classification Rules From OpenMemory

**Files:**
- Inspect: `../openmemory/supabase/functions/telegram-bot/routing.ts`
- Create: `app/domains/intents/service.py`
- Create: `app/domains/intents/types.py`
- Test: `tests/domains/intents/test_service.py`
- Modify: `app/main.py`

**Step 1: Write the failing intent tests**

Create `tests/domains/intents/test_service.py`:

```python
from app.domains.intents.service import classify_intent


def test_classify_open_loop_create_from_reminder_phrase() -> None:
    assert classify_intent("Remind me to call Yaniv tomorrow") == "open_loop_create"


def test_classify_memory_write_from_preference_phrase() -> None:
    assert classify_intent("I like coffee") == "memory_write"


def test_classify_memory_query_from_self_query() -> None:
    assert classify_intent("What do I like to drink?") == "memory_query"


def test_classify_general_chat_as_fallback() -> None:
    assert classify_intent("Tell me something interesting") == "general_chat"
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/domains/intents/test_service.py -v`
Expected: FAIL because classifier does not exist yet

**Step 3: Implement minimal classifier adapted from `openmemory` rules**

Create `app/domains/intents/types.py`:

```python
from typing import Literal

Intent = Literal[
    "memory_write",
    "memory_query",
    "open_loop_create",
    "open_loop_query",
    "research_request",
    "general_chat",
]
```

Create `app/domains/intents/service.py`:

```python
import re

from app.domains.intents.types import Intent

QUESTION_PREFIXES = re.compile(r"^(what|when|where|who|how|do i|did i|am i)\b", re.IGNORECASE)


def classify_intent(message: str) -> Intent:
    normalized = message.strip()
    lowered = normalized.lower()

    if lowered.startswith("remind me") or lowered.startswith("follow up") or lowered.startswith("schedule"):
        return "open_loop_create"

    if "what is open" in lowered or "what's open" in lowered or "open loops" in lowered:
        return "open_loop_query"

    if lowered.startswith("i like") or lowered.startswith("i prefer") or lowered.startswith("my favorite"):
        return "memory_write"

    if "?" in normalized or QUESTION_PREFIXES.search(lowered):
        return "memory_query"

    return "general_chat"
```

Modify `app/main.py` to call the classifier:

```python
from app.domains.intents.service import classify_intent

intent = classify_intent(payload.message)
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/domains/intents/test_service.py tests/api/test_health_and_ingest_contract.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/domains/intents app/main.py tests/domains/intents
git commit -m "feat: add intent classifier"
```

### Task 4: Add Decision Engine Outcomes

**Files:**
- Create: `app/domains/decisions/service.py`
- Create: `app/domains/decisions/types.py`
- Test: `tests/domains/decisions/test_service.py`
- Modify: `app/main.py`

**Step 1: Write the failing decision tests**

Create `tests/domains/decisions/test_service.py`:

```python
from app.domains.decisions.service import decide


def test_memory_write_returns_store() -> None:
    assert decide("memory_write", "I like coffee") == "STORE"


def test_open_loop_create_without_time_returns_clarify() -> None:
    assert decide("open_loop_create", "Remind me to call Yaniv") == "CLARIFY"


def test_open_loop_create_with_time_returns_execute() -> None:
    assert decide("open_loop_create", "Remind me to call Yaniv tomorrow") == "EXECUTE"


def test_general_chat_returns_respond() -> None:
    assert decide("general_chat", "Tell me something interesting") == "RESPOND"
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/domains/decisions/test_service.py -v`
Expected: FAIL because decision engine does not exist yet

**Step 3: Implement minimal decision engine**

Create `app/domains/decisions/types.py`:

```python
from typing import Literal

Decision = Literal["EXECUTE", "CLARIFY", "STORE", "RESPOND"]
```

Create `app/domains/decisions/service.py`:

```python
from app.domains.decisions.types import Decision
from app.domains.intents.types import Intent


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

Modify `app/main.py` to use `decide(...)`.

**Step 4: Run tests to verify they pass**

Run: `pytest tests/domains/decisions/test_service.py tests/api/test_health_and_ingest_contract.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/domains/decisions app/main.py tests/domains/decisions
git commit -m "feat: add decision engine"
```

### Task 5: Define Domain Schemas For Facts, Open Loops, Thoughts, And Interactions

**Files:**
- Create: `app/schemas/facts.py`
- Create: `app/schemas/open_loops.py`
- Create: `app/schemas/thoughts.py`
- Create: `app/schemas/interactions.py`
- Test: `tests/schemas/test_domain_schemas.py`

**Step 1: Write the failing schema tests**

Create `tests/schemas/test_domain_schemas.py`:

```python
from app.schemas.open_loops import OpenLoopRecord


def test_decision_is_modeled_as_open_loop_type() -> None:
    record = OpenLoopRecord(
        user_id="user-1",
        title="Choose CRM",
        loop_type="decision",
        status="open",
        horizon="next",
        entity_key=None,
        waiting_for=None,
        due_at=None,
    )

    assert record.loop_type == "decision"
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/schemas/test_domain_schemas.py -v`
Expected: FAIL because schemas do not exist yet

**Step 3: Implement domain schemas**

Create the schema modules with Pydantic `BaseModel` classes that mirror the approved v1 data model:

- `FactRecord`
- `EntityRecord`
- `OpenLoopRecord`
- `ThoughtRecord`
- `InteractionRecord`

Make `OpenLoopRecord.loop_type` support:

```python
"task" | "reminder" | "followup" | "decision" | "waiting"
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/schemas/test_domain_schemas.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/schemas/facts.py app/schemas/open_loops.py app/schemas/thoughts.py app/schemas/interactions.py tests/schemas/test_domain_schemas.py
git commit -m "feat: add v1 domain schemas"
```

### Task 6: Add Persistence Models And Repository Interfaces

**Files:**
- Create: `app/db/base.py`
- Create: `app/db/models.py`
- Create: `app/db/session.py`
- Create: `app/db/repositories/__init__.py`
- Create: `app/db/repositories/facts.py`
- Create: `app/db/repositories/open_loops.py`
- Create: `app/db/repositories/thoughts.py`
- Create: `app/db/repositories/interactions.py`
- Test: `tests/db/test_repository_contracts.py`

**Step 1: Write the failing repository contract tests**

Create `tests/db/test_repository_contracts.py`:

```python
from app.db.repositories.open_loops import OpenLoopRepository


def test_open_loop_repository_exposes_create_method() -> None:
    repository = OpenLoopRepository()
    assert hasattr(repository, "create")
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/db/test_repository_contracts.py -v`
Expected: FAIL because repositories do not exist yet

**Step 3: Implement minimal repository layer**

Create placeholder repository classes with explicit method names such as:

- `FactRepository.upsert_fact`
- `OpenLoopRepository.create`
- `OpenLoopRepository.list_open`
- `ThoughtRepository.append`
- `InteractionRepository.create`

Keep implementations minimal at first if the database wiring is not ready yet.

**Step 4: Run tests to verify they pass**

Run: `pytest tests/db/test_repository_contracts.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/db tests/db
git commit -m "feat: add repository interfaces"
```

### Task 7: Port Facts-First Runtime Retrieval

**Files:**
- Inspect: `../openmemory/supabase/functions/query-thoughts/facts-first.ts`
- Create: `app/domains/facts/service.py`
- Test: `tests/domains/facts/test_service.py`
- Create: `app/domains/context/service.py`

**Step 1: Write the failing facts-first tests**

Create `tests/domains/facts/test_service.py`:

```python
from app.domains.facts.service import resolve_fact_answer
from app.schemas.facts import FactRecord


def test_resolve_fact_answer_returns_exact_match() -> None:
    facts = [
        FactRecord(
            user_id="user-1",
            subject="user",
            predicate="likes_drink",
            value="coffee",
            confidence=1.0,
            source_interaction_id=None,
        )
    ]

    answer = resolve_fact_answer("What do I like to drink?", facts)

    assert answer == "coffee"


def test_resolve_fact_answer_returns_unknown_for_no_match() -> None:
    answer = resolve_fact_answer("Do I like sushi?", [])

    assert answer is None
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/domains/facts/test_service.py -v`
Expected: FAIL because resolver does not exist yet

**Step 3: Implement minimal facts-first resolver**

Create `app/domains/facts/service.py` with controlled matching logic adapted from `openmemory`:

- normalize query text
- detect supported self-memory question patterns
- match by predicate tokens
- return `None` on no supported answer

Create `app/domains/context/service.py` with a minimal assembler that takes structured inputs and returns a small context object.

**Step 4: Run tests to verify they pass**

Run: `pytest tests/domains/facts/test_service.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/domains/facts app/domains/context tests/domains/facts
git commit -m "feat: port facts-first retrieval"
```

### Task 8: Port Open Loop Lifecycle Rules

**Files:**
- Inspect: `../openmemory/supabase/functions/open-loops/runtime.ts`
- Inspect: `../openmemory/supabase/functions/telegram-bot/open-loops.ts`
- Create: `app/domains/open_loops/service.py`
- Test: `tests/domains/open_loops/test_service.py`

**Step 1: Write the failing open-loop tests**

Create `tests/domains/open_loops/test_service.py`:

```python
from app.domains.open_loops.service import build_open_loop_record


def test_build_open_loop_record_creates_decision_loop() -> None:
    loop = build_open_loop_record(
        user_id="user-1",
        title="Choose CRM",
        loop_type="decision",
        due_at=None,
        entity_key=None,
    )

    assert loop.loop_type == "decision"
    assert loop.status == "open"
    assert loop.horizon == "next"


def test_build_open_loop_record_marks_reminder_with_due_date_as_now() -> None:
    loop = build_open_loop_record(
        user_id="user-1",
        title="Call Yaniv",
        loop_type="reminder",
        due_at="2026-03-14T09:00:00Z",
        entity_key="yaniv",
    )

    assert loop.horizon == "now"
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/domains/open_loops/test_service.py -v`
Expected: FAIL because open-loop service does not exist yet

**Step 3: Implement minimal lifecycle helpers**

Create `app/domains/open_loops/service.py` with helpers for:

- record construction
- default status and horizon
- `decision` loop support
- placeholder stale evaluation function

**Step 4: Run tests to verify they pass**

Run: `pytest tests/domains/open_loops/test_service.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/domains/open_loops tests/domains/open_loops
git commit -m "feat: add open loop lifecycle helpers"
```

### Task 9: Add Append-Only Thoughts Logging

**Files:**
- Create: `app/domains/thoughts/service.py`
- Test: `tests/domains/thoughts/test_service.py`

**Step 1: Write the failing thoughts tests**

Create `tests/domains/thoughts/test_service.py`:

```python
from app.domains.thoughts.service import build_thought_record


def test_build_thought_record_creates_append_only_memory_log_entry() -> None:
    thought = build_thought_record(
        user_id="user-1",
        kind="memory_write",
        content="I like coffee",
        source_interaction_id="interaction-1",
    )

    assert thought.kind == "memory_write"
    assert thought.content == "I like coffee"
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/domains/thoughts/test_service.py -v`
Expected: FAIL because thoughts service does not exist yet

**Step 3: Implement append-only thoughts helper**

Create `app/domains/thoughts/service.py` with a helper that creates `ThoughtRecord` objects and does not expose update/delete operations.

**Step 4: Run tests to verify they pass**

Run: `pytest tests/domains/thoughts/test_service.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/domains/thoughts tests/domains/thoughts
git commit -m "feat: add append-only thoughts logging"
```

### Task 10: Wire `/ingest-message` To Domain Services

**Files:**
- Modify: `app/main.py`
- Create: `app/api/routes/ingest.py`
- Test: `tests/api/test_ingest_runtime.py`

**Step 1: Write the failing integration tests**

Create `tests/api/test_ingest_runtime.py`:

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


def test_ingest_message_returns_clarify_for_missing_open_loop_time() -> None:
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
    assert response.json()["decision"] == "CLARIFY"
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/api/test_ingest_runtime.py -v`
Expected: FAIL because the endpoint still returns stubbed values

**Step 3: Implement the runtime flow**

Refactor `app/main.py` and/or `app/api/routes/ingest.py` so `/ingest-message`:

- classifies the intent
- decides the outcome
- builds a minimal response string
- returns the approved response contract

Keep persistence mocked or in-memory if the repository wiring is not fully integrated yet.

**Step 4: Run tests to verify they pass**

Run: `pytest tests/api/test_ingest_runtime.py tests/api/test_health_and_ingest_contract.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/main.py app/api/routes/ingest.py tests/api/test_ingest_runtime.py
git commit -m "feat: wire ingest runtime flow"
```

### Task 11: Add Database Migrations And Local Configuration

**Files:**
- Create: `alembic.ini`
- Create: `alembic/env.py`
- Create: `alembic/versions/20260313_0001_init_core_tables.py`
- Create: `app/core/config.py`
- Test: `tests/db/test_models_metadata.py`

**Step 1: Write the failing metadata test**

Create `tests/db/test_models_metadata.py`:

```python
from app.db.models import Base


def test_core_tables_exist_in_metadata() -> None:
    table_names = set(Base.metadata.tables.keys())

    assert {"users", "interactions", "facts", "entities", "open_loops", "thoughts", "execution_logs"} <= table_names
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/db/test_models_metadata.py -v`
Expected: FAIL because ORM models are not fully defined yet

**Step 3: Implement ORM models and first migration**

Define ORM models and generate a first migration for:

- `users`
- `interactions`
- `facts`
- `entities`
- `open_loops`
- `thoughts`
- `execution_logs`

Add minimal `app/core/config.py` settings for database URL and environment.

**Step 4: Run tests to verify they pass**

Run: `pytest tests/db/test_models_metadata.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add alembic.ini alembic app/core/config.py app/db/models.py tests/db/test_models_metadata.py
git commit -m "feat: add core database models and migrations"
```

### Task 12: Add Documentation For Dify And Telegram Integration

**Files:**
- Create: `docs/dify-integration.md`
- Create: `docs/telegram-integration.md`
- Modify: `README.md`

**Step 1: Write the integration docs**

Document:

- expected `POST /ingest-message` request and response
- how Dify should call the core
- which parts remain external to the repo
- Telegram adapter responsibilities

**Step 2: Add local run instructions**

Update `README.md` with:

- install dependencies
- run app locally
- run tests
- database migration command

**Step 3: Verify docs match code**

Run:

```bash
pytest -q
```

Expected: tests pass and documentation paths match actual files

**Step 4: Commit**

```bash
git add README.md docs/dify-integration.md docs/telegram-integration.md
git commit -m "docs: add integration guides"
```

### Task 13: Final Verification

**Files:**
- Create: `docs/plans/2026-03-13-lenny-cos-fastapi-verification.md`

**Step 1: Run the focused test suite**

Run:

```bash
pytest tests/domains/intents/test_service.py -v
pytest tests/domains/decisions/test_service.py -v
pytest tests/domains/facts/test_service.py -v
pytest tests/domains/open_loops/test_service.py -v
pytest tests/domains/thoughts/test_service.py -v
pytest tests/api/test_ingest_runtime.py -v
```

Expected: all tests PASS

**Step 2: Run the full test suite**

Run:

```bash
pytest -q
```

Expected: PASS

**Step 3: Record verification evidence**

Create `docs/plans/2026-03-13-lenny-cos-fastapi-verification.md` with:

- commands run
- pass/fail result
- any known gaps

**Step 4: Commit**

```bash
git add docs/plans/2026-03-13-lenny-cos-fastapi-verification.md
git commit -m "test: record fastapi core verification"
```

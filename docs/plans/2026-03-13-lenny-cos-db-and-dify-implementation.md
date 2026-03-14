# Lenny COS DB And Dify Integration Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Extend the ultra-lean MVP with a real Postgres schema, DB-backed `/ingest-message`, a minimal `/daily-digest`, and a precise Dify UI integration document.

**Architecture:** Keep the existing flat MVP structure, but replace in-memory-only behavior with a thin real database layer. `facts`, `open_loops`, `thoughts`, and `interactions` become real tables, `/ingest-message` reads and writes them directly, and `/daily-digest` reads `open_loops` for scheduler-driven delivery.

**Tech Stack:** Python, FastAPI, Pydantic, pytest, SQLAlchemy or SQLModel, Alembic, SQLite for tests, Postgres for target runtime

---

### Task 1: Add Runtime Database Configuration And Session Management

**Files:**
- Create: `app/settings.py`
- Modify: `app/db.py`
- Test: `tests/test_settings.py`

**Step 1: Write the failing settings test**

Create `tests/test_settings.py`:

```python
from app.settings import Settings


def test_settings_exposes_database_url() -> None:
    settings = Settings(database_url="sqlite:///./test.db")

    assert settings.database_url == "sqlite:///./test.db"
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_settings.py -v`
Expected: FAIL because `app.settings` does not exist yet

**Step 3: Implement minimal settings and DB bootstrap**

Create `app/settings.py`:

```python
from pydantic import BaseModel


class Settings(BaseModel):
    database_url: str = "sqlite:///./lenny.db"
```

Modify `app/db.py` to add:

- engine creation helper
- session factory helper
- shared metadata object

Keep the module flat and minimal.

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_settings.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/settings.py app/db.py tests/test_settings.py
git commit -m "feat: add runtime database settings"
```

### Task 2: Replace Typed Dict Helpers With Real ORM Models

**Files:**
- Modify: `app/db.py`
- Test: `tests/test_metadata.py`
- Test: `tests/test_db_models.py`

**Step 1: Write the failing metadata test for real schema objects**

Update `tests/test_metadata.py`:

```python
from app.db import Base


def test_mvp_tables_exist_in_metadata() -> None:
    table_names = set(Base.metadata.tables.keys())

    assert table_names == {"facts", "open_loops", "thoughts", "interactions"}
```

**Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_metadata.py tests/test_db_models.py -v`
Expected: FAIL because `Base.metadata` is not defined yet

**Step 3: Implement ORM models**

In `app/db.py`, define:

- `Base`
- `Fact`
- `OpenLoop`
- `Thought`
- `Interaction`

Keep columns limited to the approved MVP schema:

- `facts`
- `open_loops`
- `thoughts`
- `interactions`

Retain helper constructors if still useful for tests.

**Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_metadata.py tests/test_db_models.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/db.py tests/test_metadata.py tests/test_db_models.py
git commit -m "feat: add real mvp orm models"
```

### Task 3: Make Alembic Match The Real Schema

**Files:**
- Modify: `alembic/env.py`
- Modify: `alembic/versions/20260313_0001_ultra_lean_mvp.py`
- Test: `tests/test_alembic_metadata.py`

**Step 1: Write the failing migration metadata test**

Create `tests/test_alembic_metadata.py`:

```python
from app.db import Base


def test_alembic_targets_application_metadata() -> None:
    assert "facts" in Base.metadata.tables
    assert "open_loops" in Base.metadata.tables
```

**Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_alembic_metadata.py -v`
Expected: FAIL if migration wiring does not target app metadata correctly

**Step 3: Update Alembic to use app metadata**

Modify:

- `alembic/env.py` to import `Base.metadata`
- the initial migration so it matches the ORM models exactly

Keep online runtime configuration minimal.

**Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_alembic_metadata.py tests/test_metadata.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add alembic/env.py alembic/versions/20260313_0001_ultra_lean_mvp.py tests/test_alembic_metadata.py
git commit -m "feat: align alembic with mvp schema"
```

### Task 4: Add Thin Database Read And Write Functions

**Files:**
- Modify: `app/db.py`
- Test: `tests/test_db_access.py`

**Step 1: Write the failing DB access tests**

Create `tests/test_db_access.py`:

```python
from app.db import (
    create_all,
    create_session,
    insert_fact,
    list_open_loops,
)


def test_insert_fact_persists_row(tmp_path) -> None:
    database_url = f"sqlite:///{tmp_path / 'test.db'}"
    create_all(database_url)
    session = create_session(database_url)

    insert_fact(session, user_id="user-1", subject="user", predicate="likes_drink", value="coffee")

    rows = session.execute("SELECT value FROM facts").fetchall()
    assert len(rows) == 1


def test_list_open_loops_returns_only_open_rows(tmp_path) -> None:
    database_url = f"sqlite:///{tmp_path / 'test.db'}"
    create_all(database_url)
    session = create_session(database_url)

    session.execute(
        \"\"\"
        INSERT INTO open_loops (user_id, title, loop_type, status, horizon, due_at, created_at, updated_at)
        VALUES ('user-1', 'Call Yaniv', 'reminder', 'open', 'now', NULL, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        \"\"\"
    )
    session.commit()

    rows = list_open_loops(session, "user-1")

    assert len(rows) == 1
```

**Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_db_access.py -v`
Expected: FAIL because DB access functions do not exist yet

**Step 3: Implement the thin DB access layer**

Add flat helper functions to `app/db.py`:

- `create_engine_for_url`
- `create_all`
- `create_session`
- `insert_fact`
- `insert_open_loop`
- `insert_thought`
- `insert_interaction`
- `find_fact_answer`
- `list_open_loops`

Avoid a repository class layer.

**Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_db_access.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/db.py tests/test_db_access.py
git commit -m "feat: add thin db access layer"
```

### Task 5: Expand Intents To Support Open Loop Query

**Files:**
- Modify: `app/intents.py`
- Test: `tests/test_intents.py`

**Step 1: Write the failing intent test**

Add to `tests/test_intents.py`:

```python
def test_classify_open_loop_query() -> None:
    assert classify_intent("What is open?") == "open_loop_query"
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_intents.py -v`
Expected: FAIL because `open_loop_query` is not supported yet

**Step 3: Implement the additional intent**

Modify `app/intents.py`:

- extend the `Intent` literal with `open_loop_query`
- add direct phrase-based detection for open-loop queries

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_intents.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/intents.py tests/test_intents.py
git commit -m "feat: support open loop query intent"
```

### Task 6: Make Facts Resolver Use The Database Path

**Files:**
- Modify: `app/facts.py`
- Modify: `app/db.py`
- Test: `tests/test_facts.py`

**Step 1: Write the failing DB-backed facts test**

Add to `tests/test_facts.py`:

```python
from app.db import create_all, create_session, insert_fact
from app.facts import resolve_fact_answer_from_db


def test_resolve_fact_answer_from_db_reads_matching_fact(tmp_path) -> None:
    database_url = f"sqlite:///{tmp_path / 'facts.db'}"
    create_all(database_url)
    session = create_session(database_url)

    insert_fact(session, user_id="user-1", subject="user", predicate="likes_drink", value="coffee")

    answer = resolve_fact_answer_from_db(session, "user-1", "What do I like to drink?")

    assert answer == "coffee"
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_facts.py -v`
Expected: FAIL because DB-backed resolver does not exist yet

**Step 3: Implement DB-backed fact resolution**

Modify `app/facts.py` to add:

- `resolve_fact_answer_from_db(session, user_id, message)`

Reuse existing matching rules, but source rows from the real database.

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_facts.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/facts.py app/db.py tests/test_facts.py
git commit -m "feat: add db-backed fact resolution"
```

### Task 7: Wire `/ingest-message` To Real Database Writes And Reads

**Files:**
- Modify: `app/main.py`
- Modify: `app/decisions.py`
- Test: `tests/test_ingest_runtime.py`
- Test: `tests/test_ingest_errors.py`

**Step 1: Write the failing ingest DB tests**

Create `tests/test_ingest_errors.py`:

```python
from fastapi.testclient import TestClient

from app.main import app


def test_ingest_rejects_empty_message() -> None:
    client = TestClient(app)

    response = client.post(
        "/ingest-message",
        json={"user_id": "user-1", "channel": "telegram", "message": ""},
    )

    assert response.status_code == 422
```

Update `tests/test_ingest_runtime.py` with cases for:

- memory write persists and returns `STORE`
- memory query returns stored fact answer
- open loop create persists and returns `EXECUTE` or `CLARIFY`
- open loop query returns open loop summary

**Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_ingest_runtime.py tests/test_ingest_errors.py -v`
Expected: FAIL because endpoint is not DB-backed yet

**Step 3: Implement DB-backed `/ingest-message`**

Modify `app/main.py` so the endpoint:

- opens DB session
- logs `interactions`
- writes `facts` for memory writes
- writes `thoughts` for memory writes and open loop creates
- writes `open_loops` for open loop creates
- reads `facts` for memory queries
- reads `open_loops` for open loop queries
- returns consistent response body

Use minimal error handling:

- 422 from schema validation
- 500 with stable error JSON for unhandled failures

**Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_ingest_runtime.py tests/test_ingest_errors.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/main.py app/decisions.py tests/test_ingest_runtime.py tests/test_ingest_errors.py
git commit -m "feat: back ingest runtime with database"
```

### Task 8: Add `/daily-digest` With Database Reads

**Files:**
- Modify: `app/schemas.py`
- Modify: `app/main.py`
- Test: `tests/test_daily_digest.py`

**Step 1: Write the failing digest tests**

Create `tests/test_daily_digest.py`:

```python
from fastapi.testclient import TestClient

from app.main import app


def test_daily_digest_returns_open_loop_summary() -> None:
    client = TestClient(app)

    response = client.post(
        "/daily-digest",
        json={"user_id": "user-1", "channel": "telegram"},
    )

    assert response.status_code == 200
    assert "response" in response.json()
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_daily_digest.py -v`
Expected: FAIL because endpoint does not exist yet

**Step 3: Implement minimal digest endpoint**

Add to `app/schemas.py`:

- `DailyDigestRequest`
- `DailyDigestResponse`

Modify `app/main.py`:

- add `POST /daily-digest`
- query open loops for `user_id`
- prefer `horizon = now`
- return short digest text

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_daily_digest.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/schemas.py app/main.py tests/test_daily_digest.py
git commit -m "feat: add minimal daily digest endpoint"
```

### Task 9: Add Exact Example Payloads And Dify UI Setup Guide

**Files:**
- Modify: `docs/dify-integration.md`
- Modify: `README.md`

**Step 1: Add the exact Dify UI setup**

Update `docs/dify-integration.md` with:

- choose `Workflow App`
- add `Start/Input`
- add `HTTP Request`
- add `Answer/Reply`
- method, URL, headers, body mapping, response mapping
- fallback handling

Also add the schedule-based digest workflow steps.

**Step 2: Add example payloads**

Document exact examples for:

- `memory_write`
- `open_loop_create`
- `open_loop_query`
- clarification case
- `daily_digest`

Each example must include request and expected response.

**Step 3: Cross-check docs against runtime behavior**

Run:

```bash
python -m pytest tests/test_ingest_runtime.py tests/test_daily_digest.py -v
```

Expected: PASS and documented examples match actual endpoint shapes

**Step 4: Commit**

```bash
git add docs/dify-integration.md README.md
git commit -m "docs: add exact dify ui integration guide"
```

### Task 10: Final Verification

**Files:**
- Create: `docs/plans/2026-03-13-lenny-cos-db-and-dify-verification.md`

**Step 1: Run focused verification**

Run:

```bash
python -m pytest tests/test_settings.py -v
python -m pytest tests/test_db_access.py -v
python -m pytest tests/test_facts.py -v
python -m pytest tests/test_ingest_runtime.py tests/test_ingest_errors.py -v
python -m pytest tests/test_daily_digest.py -v
```

Expected: PASS

**Step 2: Run full verification**

Run:

```bash
python -m pytest -q
```

Expected: PASS

**Step 3: Record verification evidence**

Create `docs/plans/2026-03-13-lenny-cos-db-and-dify-verification.md` with:

- commands run
- pass/fail result
- known limitations

**Step 4: Commit**

```bash
git add docs/plans/2026-03-13-lenny-cos-db-and-dify-verification.md
git commit -m "test: record db and dify integration verification"
```

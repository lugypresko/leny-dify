# UI Response Projection Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add a new UI-specific message endpoint backed by a stable `UIResponse` contract and deterministic projection layer while leaving the legacy ingest endpoint unchanged.

**Architecture:** The implementation adds contract models, thin storage adapters, and a projection module between `process_message(...)` and the static UI shell. The frontend switches to the new endpoint and renders backend-projected states directly instead of inferring state from the legacy response. The final implementation uses `RuntimeOutcome` as the projection boundary and keeps `RuntimeResult` as the legacy/runtime envelope.

**Tech Stack:** FastAPI, Pydantic, Python dataclasses, static HTML/CSS/JavaScript, pytest

---

### Task 1: Add UI contract models

**Files:**
- Create: `app/contracts/__init__.py`
- Create: `app/contracts/ui_response.py`
- Create: `tests/test_ui_response_contract.py`

**Step 1: Write the failing test**

Add tests that construct:
- `UIMeta`
- `OpenLoopSnapshotItem`
- `UICard`
- `UIResponse`

Verify:
- required fields exist
- invalid `primary_state` fails validation
- missing `meta` fields fail validation

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_ui_response_contract.py -v`
Expected: FAIL because `app.contracts.ui_response` does not exist yet.

**Step 3: Write minimal implementation**

Create Pydantic models in `app/contracts/ui_response.py`:
- `UIMeta`
- `OpenLoopSnapshotItem`
- `UICard`
- `UIResponse`

Add literal-constrained fields for:
- `primary_state`
- `kind`
- `continuity`
- `idempotency_status`

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_ui_response_contract.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/contracts/__init__.py app/contracts/ui_response.py tests/test_ui_response_contract.py
git commit -m "feat: add ui response contract models"
```

---

### Task 2: Add adapter interfaces for storage reads

**Files:**
- Create: `app/adapters/__init__.py`
- Create: `app/adapters/base.py`
- Create: `app/adapters/memory_store.py`
- Create: `app/adapters/open_loop_store.py`
- Create: `tests/test_open_loop_store_adapter.py`

**Step 1: Write the failing test**

Add tests for an `OpenLoopStoreAdapter` implementation that returns normalized snapshot items from DB rows.

Verify:
- only `status == "open"` rows are included
- rows are sorted by due ascending
- rows without due sort last
- result is capped at 5 items

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_open_loop_store_adapter.py -v`
Expected: FAIL because adapter modules do not exist yet.

**Step 3: Write minimal implementation**

Create:
- `BaseAdapter`
- `MemoryStoreAdapter` interface placeholder
- `OpenLoopStoreAdapter` interface
- a DB-backed `DbOpenLoopStoreAdapter` that wraps existing `app.db.list_open_loops`

Keep this layer thin and read-focused.

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_open_loop_store_adapter.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/adapters/__init__.py app/adapters/base.py app/adapters/memory_store.py app/adapters/open_loop_store.py tests/test_open_loop_store_adapter.py
git commit -m "feat: add storage adapter interfaces"
```

---

### Task 3: Add deterministic projection layer

**Files:**
- Create: `app/projection/__init__.py`
- Create: `app/projection/ui_projection.py`
- Create: `tests/test_ui_projection.py`

**Step 1: Write the failing test**

Add unit tests for `project_runtime_outcome_to_ui_response(...)` covering:
- `normal`
- `memory_saved`
- `clarification_needed`
- `open_loop_created`
- `error`
- replayed idempotency meta
- approval-like blocked flow mapped to `error`

Verify exact `primary_state`, card presence, quick replies, and snapshot behavior.

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_ui_projection.py -v`
Expected: FAIL because projection module does not exist yet.

**Step 3: Write minimal implementation**

Implement:
- deterministic state mapping from `RuntimeOutcome`
- fixed card copy/templates
- clarification quick replies for time questions
- `meta` population
- `open_loops_snapshot` lookup via `OpenLoopStoreAdapter`

Do not change `process_message(...)` behavior yet beyond reading its result.

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_ui_projection.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/projection/__init__.py app/projection/ui_projection.py tests/test_ui_projection.py
git commit -m "feat: add ui response projection layer"
```

---

### Task 4: Add new UI endpoint without changing legacy ingest

**Files:**
- Modify: `app/main.py`
- Modify: `app/schemas.py`
- Create: `tests/test_ui_message_endpoint.py`

**Step 1: Write the failing test**

Add API tests for:
- `POST /ui/message` returns `UIResponse`
- `/ingest-message` response shape stays unchanged
- replayed response returns `idempotency_status = "replayed"`

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_ui_message_endpoint.py -v`
Expected: FAIL because `/ui/message` does not exist yet.

**Step 3: Write minimal implementation**

Add:
- request reuse or mirrored request model for UI message POST
- response model using `UIResponse`
- endpoint that calls `process_message(...)`
- projection call using the new adapter
- trace id wiring into `meta`

Do not modify the legacy `IngestMessageResponse`.

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_ui_message_endpoint.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add app/main.py app/schemas.py tests/test_ui_message_endpoint.py
git commit -m "feat: add ui message endpoint"
```

---

### Task 5: Switch UI shell to the new contract

**Files:**
- Modify: `app/static/ui/app.js`
- Optionally modify: `app/static/ui/index.html`
- Optionally modify: `app/static/ui/styles.css`
- Create: `tests/test_ui_shell_contract_mapping.md`

**Step 1: Write the failing test**

Write a lightweight verification checklist or JS-focused test coverage for:
- request goes to `/ui/message`
- no dependency on `verdict`
- no dependency on `intent`
- rendering based on `primary_state`
- rendering `optional_card`
- rendering `optional_quick_replies`
- rendering `open_loops_snapshot`

If no JS test harness exists, create a manual verification doc and a minimal pure-function unit path in JS if feasible.

**Step 2: Run test to verify it fails**

Run the chosen verification path.
Expected: FAIL because the shell still consumes the old response shape.

**Step 3: Write minimal implementation**

Refactor `app.js` to:
- call `/ui/message`
- build timeline from `UIResponse`
- remove legacy branching on `verdict` and `intent`
- render snapshot from `open_loops_snapshot`
- keep local clarification UI behavior only where the contract requires it
- use a local progress indicator for `Understood`, `Analyzed`, `Ready`, and `Completed`

**Step 4: Run test to verify it passes**

Run the chosen verification path again.
Expected: PASS

**Step 5: Commit**

```bash
git add app/static/ui/app.js app/static/ui/index.html app/static/ui/styles.css tests/test_ui_shell_contract_mapping.md
git commit -m "feat: switch ui shell to ui response contract"
```

---

### Task 6: Run focused regression checks

**Files:**
- No code changes required unless regressions are found

**Step 1: Run backend tests**

Run: `pytest tests/test_ui_response_contract.py tests/test_open_loop_store_adapter.py tests/test_ui_projection.py tests/test_ui_message_endpoint.py -v`
Expected: PASS

**Step 2: Run broader app tests if present**

Run: `pytest -q`
Expected: PASS or a clearly understood existing failure unrelated to this work.

**Step 3: Run manual UI smoke check**

Verify:
- `/ui` loads
- send plain chat message -> `normal`
- send memory save message -> `memory_saved`
- send reminder without time -> `clarification_needed`
- answer clarification with time -> `open_loop_created`
- forced failure path renders `error`
- progress row shows local status without exposing internal ops

**Step 4: Commit final stabilization changes if needed**

```bash
git add .
git commit -m "test: verify ui response projection flow"
```

---

## Status

Completed on March 17, 2026:
- contract models
- adapters
- `/ui/message`
- deterministic projection via `RuntimeOutcome`
- reminder clarification TTL/overwrite handling
- local progress UX in the static UI shell

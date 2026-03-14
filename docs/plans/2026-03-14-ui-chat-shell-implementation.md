# UI Unified Causal Timeline Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Replace the current chat-shell presentation with a unified causal timeline UI that shows what the user said, what Lenny did, and what state now exists, while staying mock-first and ready for `/ingest-message` integration.

**Architecture:** Serve a static UI from FastAPI. Render a single timeline of typed event items plus a compact open-loops strip. Keep transport behind a `chatService` adapter so mock scenarios and live API integration share the same normalized timeline model.

**Tech Stack:** FastAPI, Python 3.11, static HTML, CSS, vanilla JavaScript, pytest, fastapi.testclient

---

### Task 1: Reframe The Shell Around Timeline + Composer + Open Loops Strip

**Files:**
- Modify: `app/static/ui/index.html`
- Modify: `app/static/ui/styles.css`
- Test: `tests/test_ui_shell.py`

**Step 1: Write the failing test**

```python
def test_ui_shell_contains_timeline_composer_and_open_loops_strip() -> None:
    client = TestClient(app)

    response = client.get("/ui")

    assert 'data-testid="timeline"' in response.text
    assert 'data-testid="composer-form"' in response.text
    assert 'data-testid="open-loops-strip"' in response.text
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ui_shell.py::test_ui_shell_contains_timeline_composer_and_open_loops_strip -v`

Expected: FAIL because the shell still reflects the older chat-card structure.

**Step 3: Write minimal implementation**

Reshape the HTML into:

- `Lenny` header
- unified timeline list
- composer
- bottom open loops strip

Remove any fixed summary concept and do not use a desktop side panel.

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_ui_shell.py::test_ui_shell_contains_timeline_composer_and_open_loops_strip -v`

Expected: PASS.

**Step 5: Commit**

```bash
git add app/static/ui/index.html app/static/ui/styles.css tests/test_ui_shell.py
git commit -m "feat: reframe ui around unified timeline"
```

### Task 2: Introduce Typed Timeline Items

**Files:**
- Modify: `app/static/ui/index.html`
- Modify: `app/static/ui/styles.css`
- Modify: `app/static/ui/app.js`
- Test: `tests/test_ui_shell.py`

**Step 1: Write the failing test**

```python
def test_ui_bootstraps_all_timeline_item_types() -> None:
    client = TestClient(app)

    response = client.get("/ui")

    assert 'data-item-type="capture_item"' in response.text
    assert 'data-item-type="assistant_message"' in response.text
    assert 'data-item-type="consequence_item"' in response.text
    assert 'data-item-type="recall_item"' in response.text
    assert 'data-item-type="resurface_item"' in response.text
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ui_shell.py::test_ui_bootstraps_all_timeline_item_types -v`

Expected: FAIL because the timeline item taxonomy does not exist yet.

**Step 3: Write minimal implementation**

Seed mock-first timeline items in the HTML or first render pass using the approved model:

- `capture_item`
- `assistant_message`
- `consequence_item`
- `recall_item`
- `resurface_item`

Keep `assistant_message` plain text only.

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_ui_shell.py::test_ui_bootstraps_all_timeline_item_types -v`

Expected: PASS.

**Step 5: Commit**

```bash
git add app/static/ui/index.html app/static/ui/styles.css app/static/ui/app.js tests/test_ui_shell.py
git commit -m "feat: add typed timeline items"
```

### Task 3: Move Continuity Into Cards Instead Of Standalone Items

**Files:**
- Modify: `app/static/ui/index.html`
- Modify: `app/static/ui/styles.css`
- Modify: `app/static/ui/app.js`
- Test: `tests/test_ui_shell.py`

**Step 1: Write the failing test**

```python
def test_ui_cards_expose_continuity_states_without_continuity_items() -> None:
    client = TestClient(app)

    response = client.get("/ui")

    assert 'data-continuity="known"' in response.text
    assert 'data-continuity="open"' in response.text
    assert 'data-continuity="pending"' in response.text
    assert 'data-item-type="continuity"' not in response.text
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ui_shell.py::test_ui_cards_expose_continuity_states_without_continuity_items -v`

Expected: FAIL because continuity is not yet modeled correctly.

**Step 3: Write minimal implementation**

Render continuity state badges or labels inside cards only:

- `known`
- `open`
- `pending`
- `closed`

Do not render continuity as its own timeline item.

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_ui_shell.py::test_ui_cards_expose_continuity_states_without_continuity_items -v`

Expected: PASS.

**Step 5: Commit**

```bash
git add app/static/ui/index.html app/static/ui/styles.css app/static/ui/app.js tests/test_ui_shell.py
git commit -m "feat: move continuity into timeline cards"
```

### Task 4: Restrict Cards To Structured System Moments

**Files:**
- Modify: `app/static/ui/app.js`
- Modify: `app/static/ui/styles.css`
- Test: `tests/test_ui_shell.py`

**Step 1: Write the failing test**

```python
def test_plain_assistant_messages_do_not_render_cards() -> None:
    client = TestClient(app)

    response = client.get("/ui-static/app.js")

    assert "assistant_message" in response.text
    assert "consequence_item" in response.text
    assert "recall_item" in response.text
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ui_shell.py::test_plain_assistant_messages_do_not_render_cards -v`

Expected: FAIL because rendering rules for plain assistant text are not encoded yet.

**Step 3: Write minimal implementation**

Ensure cards render only for:

- `consequence_item`
- `recall_item`
- `resurface_item`
- `error_item`
- `approval_item`
- `clarification_item`

Ensure `assistant_message` renders plain text without any card container.

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_ui_shell.py::test_plain_assistant_messages_do_not_render_cards -v`

Expected: PASS.

**Step 5: Commit**

```bash
git add app/static/ui/app.js app/static/ui/styles.css tests/test_ui_shell.py
git commit -m "feat: limit cards to structured system moments"
```

### Task 5: Normalize Mock Responses Into Timeline Events

**Files:**
- Modify: `app/static/ui/app.js`
- Test: `tests/test_ui_shell.py`

**Step 1: Write the failing test**

```python
def test_ui_javascript_defines_timeline_normalization() -> None:
    client = TestClient(app)

    response = client.get("/ui-static/app.js")

    assert "normalizeTimelineResponse" in response.text
    assert "capture_item" in response.text
    assert "openLoops" in response.text
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ui_shell.py::test_ui_javascript_defines_timeline_normalization -v`

Expected: FAIL because the old mock model is not timeline-first.

**Step 3: Write minimal implementation**

Create a normalization layer that returns:

- `timeline`
- `openLoops`

Each submit should append a `capture_item` first, then the structured response items.

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_ui_shell.py::test_ui_javascript_defines_timeline_normalization -v`

Expected: PASS.

**Step 5: Commit**

```bash
git add app/static/ui/app.js tests/test_ui_shell.py
git commit -m "feat: normalize mock responses into timeline events"
```

### Task 6: Add Clarification, Approval, Recall, Resurface, And Error Flows

**Files:**
- Modify: `app/static/ui/app.js`
- Modify: `app/static/ui/index.html`
- Modify: `app/static/ui/styles.css`
- Test: `tests/test_ui_shell.py`

**Step 1: Write the failing test**

```python
def test_ui_supports_structured_system_moment_types() -> None:
    client = TestClient(app)

    response = client.get("/ui")

    assert 'data-item-type="clarification_item"' in response.text
    assert 'data-item-type="error_item"' in response.text
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ui_shell.py::test_ui_supports_structured_system_moment_types -v`

Expected: FAIL because those flows are not fully modeled yet.

**Step 3: Write minimal implementation**

Add mock scenarios and renderers for:

- clarification
- approval
- recall
- resurface
- error

Each should use cards only when structured state matters.

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_ui_shell.py::test_ui_supports_structured_system_moment_types -v`

Expected: PASS.

**Step 5: Commit**

```bash
git add app/static/ui/index.html app/static/ui/styles.css app/static/ui/app.js tests/test_ui_shell.py
git commit -m "feat: add structured system timeline flows"
```

### Task 7: Move Open Loops To A Bottom Strip Snapshot

**Files:**
- Modify: `app/static/ui/index.html`
- Modify: `app/static/ui/styles.css`
- Modify: `app/static/ui/app.js`
- Test: `tests/test_ui_shell.py`

**Step 1: Write the failing test**

```python
def test_ui_open_loops_render_in_bottom_strip() -> None:
    client = TestClient(app)

    response = client.get("/ui")

    assert 'data-testid="open-loops-strip"' in response.text
    assert 'data-open-loop-id=' in response.text
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ui_shell.py::test_ui_open_loops_render_in_bottom_strip -v`

Expected: FAIL because open loops still live in the older layout model.

**Step 3: Write minimal implementation**

Render the current open loops in a compact strip below the composer.
Do not use a side panel.
Do not turn the strip into a summary of the whole system.

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_ui_shell.py::test_ui_open_loops_render_in_bottom_strip -v`

Expected: PASS.

**Step 5: Commit**

```bash
git add app/static/ui/index.html app/static/ui/styles.css app/static/ui/app.js tests/test_ui_shell.py
git commit -m "feat: add bottom open loops strip"
```

### Task 8: Polish Interaction Behavior

**Files:**
- Modify: `app/static/ui/app.js`
- Modify: `app/static/ui/styles.css`
- Modify: `app/static/ui/index.html`
- Test: `tests/test_ui_shell.py`

**Step 1: Write the failing test**

```python
def test_ui_preserves_input_and_interaction_hooks() -> None:
    client = TestClient(app)

    response = client.get("/ui")

    assert 'data-testid="composer-input"' in response.text
    assert 'id="retry-button"' in response.text
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ui_shell.py::test_ui_preserves_input_and_interaction_hooks -v`

Expected: FAIL if the new timeline shell dropped interaction hooks.

**Step 3: Write minimal implementation**

Ensure:

- Enter-to-send
- disabled state while in flight
- scroll to latest timeline event
- retry behavior after failure
- responsive layout with the open loops strip still visible on mobile

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_ui_shell.py::test_ui_preserves_input_and_interaction_hooks -v`

Expected: PASS.

**Step 5: Commit**

```bash
git add app/static/ui/index.html app/static/ui/styles.css app/static/ui/app.js tests/test_ui_shell.py
git commit -m "feat: polish unified timeline interactions"
```

### Task 9: Adapt Live API Integration To Timeline Normalization

**Files:**
- Modify: `app/static/ui/app.js`
- Check: `docs/contracts/dify_lenny_ingest_message.md`
- Check: `features/UI/ui_states.md`
- Test: `tests/test_ui_shell.py`

**Step 1: Write the failing test**

```python
def test_ui_page_keeps_ingest_endpoint_in_transport_layer() -> None:
    client = TestClient(app)

    response = client.get("/ui-static/app.js")

    assert "/ingest-message" in response.text
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ui_shell.py::test_ui_page_keeps_ingest_endpoint_in_transport_layer -v`

Expected: FAIL because live transport is not yet adapted to the timeline model.

**Step 3: Write minimal implementation**

Replace the mock adapter with an HTTP-backed adapter that converts `/ingest-message` envelopes into:

- timeline items
- continuity states inside cards
- open loops strip updates when applicable

Keep business meaning in FastAPI and UI meaning in rendering only.

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_ui_shell.py::test_ui_page_keeps_ingest_endpoint_in_transport_layer -v`

Expected: PASS.

**Step 5: Commit**

```bash
git add app/static/ui/app.js tests/test_ui_shell.py
git commit -m "feat: adapt ingest transport to unified timeline"
```

### Task 10: Full Verification

**Files:**
- Check: `tests/test_ui_shell.py`
- Check: `tests/test_app_smoke.py`
- Check: `docs/acceptance/dify_e2e_scenarios.md`

**Step 1: Run targeted tests**

Run: `python -m pytest tests/test_ui_shell.py tests/test_app_smoke.py -q`

Expected: PASS.

**Step 2: Run full test suite**

Run: `python -m pytest -q`

Expected: PASS.

**Step 3: Manual verification**

Run:

```powershell
python -m uvicorn app.main:app --reload
```

Open `/ui` and verify:

- the timeline reads as one causal story
- plain assistant text does not render cards
- cards appear only for structured system moments
- continuity states appear inside cards only
- the open loops strip behaves like a present-state snapshot
- retry and error flows stay readable on mobile and desktop

**Step 4: Commit**

```bash
git add app/static/ui app/main.py app/ui.py tests/test_ui_shell.py
git commit -m "test: verify unified timeline ui flow"
```

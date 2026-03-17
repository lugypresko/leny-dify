# Mission Builder Clarification-First Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add a small `Mission Builder` layer so complex requests clarify missing material information, summarize understanding, and then execute in the same ready turn.

**Architecture:** Keep the existing UI response contract unchanged. Add an internal `MissionSpec` builder and a mission clarification path inside runtime, with a lifecycle distinct from reminder clarification even if some persistence mechanics are reused.

**Tech Stack:** Python, FastAPI, SQLAlchemy, pytest

---

### Task 1: Add mission-spec tests for Mission Builder detection

**Files:**
- Create: `tests/test_mission_spec.py`
- Modify: `app/intents.py`

**Step 1: Write the failing test**

Add tests that define which messages are Mission Builder candidates:
- `תכין לי אסטרטגיית שיווק` should be detected as a complex mission request
- `hello` should not

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_mission_spec.py -q`
Expected: FAIL because mission detection does not exist yet

**Step 3: Write minimal implementation**

Add the smallest Mission Builder detection helper in `app/intents.py` or a new helper module.

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_mission_spec.py -q`
Expected: PASS

**Step 5: Commit**

Run:
```bash
git add tests/test_mission_spec.py app/intents.py
git commit -m "feat: detect complex mission requests"
```

### Task 2: Add MissionSpec model and 3-type extraction tests

**Files:**
- Create: `app/mission_spec.py`
- Modify: `tests/test_mission_spec.py`

**Step 1: Write the failing test**

Add tests for:
- partial `MissionSpec` from `תכין לי אסטרטגיית שיווק`
- `missing_fields` includes `goal` and `target_audience`
- direct ready example with enough input produces `is_ready = True`
- mission typing is limited to:
  - `marketing_strategy`
  - `market_research`
  - `content_strategy`

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_mission_spec.py -q`
Expected: FAIL because `MissionSpec` does not exist yet

**Step 3: Write minimal implementation**

Create:
- `MissionSpec` dataclass
- `build_mission_spec(message: str) -> MissionSpec`
- minimal heuristics for `mission_type` and only the v1 required fields

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_mission_spec.py -q`
Expected: PASS

**Step 5: Commit**

Run:
```bash
git add tests/test_mission_spec.py app/mission_spec.py
git commit -m "feat: add mission spec extraction"
```

### Task 3: Extend pending clarification persistence for Mission Builder context

**Files:**
- Modify: `app/db.py`
- Modify: `tests/test_ui_message_endpoint.py`

**Step 1: Write the failing test**

Add a test where:
- user sends `תכין לי אסטרטגיית שיווק`
- the pending clarification store can carry Mission Builder context instead of reminder-only semantics

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ui_message_endpoint.py -k mission -q`
Expected: FAIL because pending clarification does not yet support mission context

**Step 3: Write minimal implementation**

Extend pending clarification storage with the minimum extra data needed:
- `clarification_kind` or equivalent discriminator for Mission Builder
- enough original message context to continue mission-building

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_ui_message_endpoint.py -k mission -q`
Expected: PASS

**Step 5: Commit**

Run:
```bash
git add app/db.py tests/test_ui_message_endpoint.py
git commit -m "feat: persist mission clarification context"
```

### Task 4: Add runtime clarification for Mission Builder requests

**Files:**
- Modify: `app/runtime.py`
- Modify: `tests/test_ui_message_endpoint.py`

**Step 1: Write the failing test**

Add a test for:
- `תכין לי אסטרטגיית שיווק`
- response `primary_state == "clarification_needed"`
- short question asking for the missing goal

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ui_message_endpoint.py -k "strategy or mission" -q`
Expected: FAIL because runtime does not yet route these requests to clarification

**Step 3: Write minimal implementation**

In `app/runtime.py`:
- detect Mission Builder candidates
- build partial `MissionSpec`
- if a missing essential field exists, ask one question
- store pending Mission Builder clarification

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_ui_message_endpoint.py -k "strategy or mission" -q`
Expected: PASS

**Step 5: Commit**

Run:
```bash
git add app/runtime.py tests/test_ui_message_endpoint.py
git commit -m "feat: clarify missing mission inputs"
```

### Task 5: Add follow-up answer handling for Mission Builder clarification

**Files:**
- Modify: `app/runtime.py`
- Modify: `tests/test_ui_message_endpoint.py`

**Step 1: Write the failing test**

Add a test for:
- user: `תכין לי אסטרטגיית שיווק`
- Lenny asks for goal
- user: `לידים`
- Lenny asks for target audience
- user: `CTOs SaaS 50-200`
- mission becomes ready
- in each turn, only one question is asked

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ui_message_endpoint.py -k mission -q`
Expected: FAIL because runtime cannot continue Mission Builder clarification across turns

**Step 3: Write minimal implementation**

In `app/runtime.py`:
- read pending Mission Builder clarification
- merge the new answer into `MissionSpec`
- ask the next missing-field question if still incomplete
- stop asking as soon as the mission becomes ready
- clear the pending mission clarification when ready

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_ui_message_endpoint.py -k mission -q`
Expected: PASS

**Step 5: Commit**

Run:
```bash
git add app/runtime.py tests/test_ui_message_endpoint.py
git commit -m "feat: continue mission clarification across turns"
```

### Task 6: Add same-turn summary plus execution when ready

**Files:**
- Modify: `app/runtime.py`
- Modify: `tests/test_ui_message_endpoint.py`

**Step 1: Write the failing test**

Add a test asserting that when the mission becomes ready:
- response `primary_state == "normal"`
- `assistant_text` is a short summary of what Lenny understood
- no internal ops language appears
- summary and execution happen in the same turn

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ui_message_endpoint.py -k mission -q`
Expected: FAIL because runtime does not emit same-turn summary plus execution yet

**Step 3: Write minimal implementation**

Add summary-copy generation based on the built `MissionSpec`, then continue execution in that same turn.

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_ui_message_endpoint.py -k mission -q`
Expected: PASS

**Step 5: Commit**

Run:
```bash
git add app/runtime.py tests/test_ui_message_endpoint.py
git commit -m "feat: summarize and execute ready mission"
```

### Task 7: Add timeout, overwrite, and topic-switch tests for Mission Builder clarification

**Files:**
- Modify: `tests/test_ui_message_endpoint.py`
- Modify: `app/runtime.py`
- Modify: `app/db.py`

**Step 1: Write the failing test**

Add tests for:
- timeout after 1 hour
- new mission request overwrites older mission clarification
- unrelated topic switch cancels mission clarification
- reminder clarification and Mission Builder clarification remain distinct lifecycles

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ui_message_endpoint.py -k mission -q`
Expected: FAIL on at least one lifecycle rule

**Step 3: Write minimal implementation**

Reuse selected clarification lifecycle mechanics for Mission Builder clarification, but keep its lifecycle distinct from reminder clarification.

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_ui_message_endpoint.py -k mission -q`
Expected: PASS

**Step 5: Commit**

Run:
```bash
git add app/runtime.py app/db.py tests/test_ui_message_endpoint.py
git commit -m "feat: harden mission clarification lifecycle"
```

### Task 8: Update feature docs and projection rules

**Files:**
- Modify: `features/chat-ui-foundation-v1/02_prd.md`
- Modify: `features/chat-ui-foundation-v1/03_ui_states.md`
- Modify: `features/ui-response-projection-v1/04_mapping_rules.md`
- Modify: `features/ui-response-projection-v1/05_response_examples.md`

**Step 1: Write the failing doc checklist**

Create a checklist for:
- Mission Builder clarification under existing `clarification_needed`
- same-turn summary plus execution under `normal`
- no new UI primary state in v1

**Step 2: Verify docs are currently missing this**

Run: `rg -n "MissionSpec|Mission Builder|mission clarification|what I understand" features`
Expected: no complete coverage

**Step 3: Write minimal documentation updates**

Document:
- Mission Builder rule
- summary-plus-execution behavior
- one-question-at-a-time clarification
- 3 mission types only
- required fields per mission type

**Step 4: Verify docs are updated**

Run: `rg -n "MissionSpec|Mission Builder|mission clarification|what I understand" features`
Expected: matching lines in the updated files

**Step 5: Commit**

Run:
```bash
git add features/chat-ui-foundation-v1/02_prd.md features/chat-ui-foundation-v1/03_ui_states.md features/ui-response-projection-v1/04_mapping_rules.md features/ui-response-projection-v1/05_response_examples.md
git commit -m "docs: add mission clarification behavior"
```

### Task 9: Run full verification

**Files:**
- Modify: none

**Step 1: Run focused mission tests**

Run: `python -m pytest tests/test_mission_spec.py tests/test_ui_message_endpoint.py -k mission -q`
Expected: PASS

**Step 2: Run full test suite**

Run: `python -m pytest -q`
Expected: PASS

**Step 3: Record verification outcome**

Save final verification notes if needed in `docs/plans/`.

**Step 4: Commit**

Run:
```bash
git add .
git commit -m "test: verify mission clarification flow"
```

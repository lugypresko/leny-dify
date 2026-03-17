# 04_mapping_rules.md

## Feature
ui-response-projection-v1

## Purpose

Define the exact mapping from `RuntimeOutcome` to the UI-facing response contract.

This file is normative.
If this file conflicts with exploratory notes in the PRD or older UI notes, this file wins.

The goal is to ensure:
- one primary UI state per assistant turn
- no frontend business inference
- stable rendering on mobile and desktop
- predictable merged-card behavior in the unified causal timeline

---

## Core rule

Each assistant turn must map to exactly one `primary_state`.

Allowed contract states:
- `normal`
- `memory_saved`
- `clarification_needed`
- `open_loop_created`
- `recall`
- `resurface`
- `approval_required`
- `error`

The UI must not infer a different state from raw runtime details.

---

## v1 runtime policy

### Runtime-enabled in v1
These states may be returned by real runtime execution:
- `normal`
- `memory_saved`
- `clarification_needed`
- `open_loop_created`
- `error`

### Schema-visible but runtime-disabled in v1
These states exist in the contract, examples, and frontend renderer, but are not returned by live runtime flows:
- `recall`
- `resurface`

### Schema-visible but policy-blocked in v1
This state exists in the contract, but real runtime flows must not return it yet:
- `approval_required`

If a real runtime flow would require approval before a proper approval flow exists, return `error` with fixed copy instead.

---

## Required output shape

Every projected UI response must contain:
- `assistant_text`
- `primary_state`
- `open_loops_snapshot`
- `meta`

Optional fields:
- `optional_card`
- `optional_quick_replies`

### Stable meta contract
`meta` is required and must always contain:
- `trace_id`
- `idempotency_status`
- `retryable`

Allowed `meta` shape:

```json
{
  "trace_id": "string",
  "idempotency_status": "new | replayed",
  "retryable": true
}
```

The backend owns `meta`.
Do not omit fields, change formats, or add fields without versioning.

---

## Global mapping rules

### G1 - assistant_text
`assistant_text` is always required.

Reason:
The timeline always needs a plain assistant message, even when a card is also shown.

### G2 - one visible state
A turn may have multiple internal outcomes, but only one UI `primary_state`.

Reason:
The UI must stay legible and not present mixed semantic authority.

### G3 - hidden secondary outcomes
If the runtime produces secondary outcomes that do not win the priority rule:
- do not show them in `optional_card`
- do not include them in `meta`
- do not surface them in any other user-visible field

Rule:
One turn = one visible state transition.

### G4 - merged cards by default
For simple consequence + world state changes, use one merged card.

Examples:
- memory saved + known
- clarification needed + pending
- open loop created + open
- approval required + pending

### G5 - continuity lives inside the card
In v1, continuity is represented as card metadata, not as a separate event block.

Allowed values:
- `known`
- `pending`
- `open`
- `closed`

### G6 - open_loops_snapshot always exists
`open_loops_snapshot` must always be returned as an array, even if empty.

### G7 - frontend is renderer only
The frontend may map item types to visual components, but must not:
- reinterpret intent
- reconstruct side effects
- decide whether a card should exist
- infer continuity from raw runtime data

---

## Rule table

| primary_state | runtime status in v1 | assistant_text | card required | card kind | continuity | quick replies | open_loops_snapshot |
|---|---|---|---:|---|---|---|---|
| normal | enabled | required | no | - | - | optional | required |
| memory_saved | enabled | required | yes | consequence | known | no | required |
| clarification_needed | enabled | required | yes | clarification | pending | optional | required |
| open_loop_created | enabled | required | yes | consequence | open | no | required |
| recall | schema-only | required | optional | recall | known | no | required |
| resurface | schema-only | required | yes | resurface | open or pending | no | required |
| approval_required | blocked | required | yes | approval | pending | optional | required |
| error | enabled | required | optional | error | pending or omitted | no | required |

---

## State-specific rules

### 1. normal

#### Meaning
Plain conversational assistant response.
No meaningful system state transition needs to be surfaced.

#### Rules
- `assistant_text` required
- no card by default
- quick replies optional
- `open_loops_snapshot` required

#### Use for
- ordinary conversational reply
- acknowledgement with no memory/action creation
- unsupported but non-error requests
- recall-like requests in v1, because live runtime does not emit `recall` yet
- first-turn identity question when preferred form of address is not known yet
- personalized greeting when preferred form of address is already known
- Mission Builder ready turn, where the backend returns a short summary and continues execution in the same turn

---

### 2. memory_saved

#### Meaning
A stable preference/fact was persisted.

#### Rules
- `assistant_text` required
- merged card required
- `optional_card.kind = consequence`
- `optional_card.continuity = known`
- no quick replies
- `open_loops_snapshot` required

#### Card shape
- eyebrow: `Memory saved`
- title: deterministic normalized saved memory
- body: fixed template copy
- continuity: `known`

#### Must not use when
- memory was not actually persisted
- backend is unsure
- save failed

---

### 3. clarification_needed

#### Meaning
The system cannot safely continue because one missing field must be resolved.

#### Rules
- `assistant_text` required
- clarification card required
- `optional_card.kind = clarification`
- `optional_card.continuity = pending`
- quick replies optional
- `open_loops_snapshot` required

#### Card shape
- eyebrow: `Clarification needed`
- title: missing field label
- body: short fixed-template clarification question
- continuity: `pending`

#### Lifecycle policy
- valid answer -> transition to `open_loop_created`
- invalid answer -> remain in `clarification_needed` with reformulated copy
- topic switch -> soft cancel the clarification and treat the new turn normally
- timeout -> clarification expires, no auto-resume
- new clarification while one exists -> previous pending clarification is overwritten
- one question at a time
- Mission Builder uses this state for its own lifecycle, separate from reminder clarification

Rule:
Only one active clarification per user in v1.

---

### 4. open_loop_created

#### Meaning
A reminder/follow-up/open loop was created successfully.

#### Rules
- `assistant_text` required
- merged card required
- `optional_card.kind = consequence`
- `optional_card.continuity = open`
- no quick replies
- `open_loops_snapshot` required and must include the new loop if applicable

#### Card shape
- eyebrow: `Open loop created`
- title: deterministic normalized loop title
- body: fixed template copy
- continuity: `open`

#### Must not use when
- no open loop was actually persisted
- pending clarification still blocks creation
- Mission Builder does not use this state for the ready turn in v1

---

### 5. recall

#### Meaning
The system is returning previously stored knowledge/memory.

#### v1 policy
`recall` exists in the contract and examples only.
The frontend must be able to render it, but live runtime does not return it yet.

If the user asks for recall in v1:
- runtime returns `normal`
- use regular conversational copy

---

### 6. resurface

#### Meaning
The system proactively or reactively brings an already-existing item back into attention.

#### v1 policy
`resurface` exists in the contract and examples only.
The frontend must be able to render it, but live runtime does not return it yet.

If demos or tests need it:
- use fixtures
- do not emit it from production runtime

---

### 7. approval_required

#### Meaning
An external or sensitive action must not proceed without explicit confirmation.

#### v1 policy
`approval_required` exists in the contract, but real runtime flows must not emit it yet.

If a runtime flow would require approval:
- return `error`
- use fixed copy that the action is not supported yet

Do not emit `approval_required` from live runtime until a real approval flow exists.

---

### 8. error

#### Meaning
The system could not safely complete the request.

#### Rules
- `assistant_text` required
- error card optional but recommended
- if card exists: `optional_card.kind = error`
- continuity may be omitted, or `pending` if the failed operation remains unresolved
- no quick replies by default
- `open_loops_snapshot` required

#### Must not do
- fake success wording
- emit `memory_saved` or `open_loop_created` if persistence failed
- expose approval-needed behavior as `approval_required` in live v1 runtime

---

## Priority rule

If multiple semantic outcomes exist internally, choose one `primary_state` using this priority order:

1. `error`
2. `approval_required`
3. `clarification_needed`
4. `open_loop_created`
5. `memory_saved`
6. `resurface`
7. `recall`
8. `normal`

Reason:
blocking states must dominate informative ones.

After priority is resolved, all losing outcomes remain internal only.

Mission Builder does not introduce a new primary state. It uses `clarification_needed` while missing fields remain, and `normal` when the mission becomes ready and the summary is emitted.

---

## Card rules

### Card required means
- `optional_card` must exist
- it must contain valid `kind`, `eyebrow`, `title`
- `continuity` is required when defined by state rules

### Card optional means
- omit entirely if it adds no value
- do not send empty card containers

### Card forbidden means
- omit `optional_card`

---

## Quick reply rules

Quick replies are allowed only when they reduce friction without creating ambiguity.

Strong fits:
- `clarification_needed`
- `approval_required`

Weak fits:
- `normal`

Do not use quick replies as a substitute for `assistant_text`.

---

## open_loops_snapshot rules

`open_loops_snapshot` is:
- a UI utility projection
- not the causal narrative
- always present
- sourced from the database after commit

### Inclusion policy
Include only open loops with `status = open`.

If the current turn created a loop successfully:
- include the newly created loop in the snapshot

Do not include:
- pending clarifications
- approval requests
- closed loops

### Ordering
- sort by due time ascending
- items without due time go last

### Limit
- return at most 5 items

### Item shape

```json
{
  "id": "string",
  "title": "string",
  "dueLabel": "string"
}
```

If no open loops exist:
- return `[]`

---

## Validation rules

A projected response is invalid if:
- `assistant_text` is missing
- `primary_state` is unknown
- `primary_state` is not allowed by the contract
- a live v1 runtime emits `recall` or `resurface`
- a live v1 runtime emits `approval_required`
- `open_loops_snapshot` is not an array
- a required card is missing
- a forbidden card is present
- `continuity` is invalid
- quick replies are malformed
- `meta` is missing or incomplete

---

## Ownership

The backend projection layer owns this mapping.

Input:
- `RuntimeOutcome`

The frontend renders what it receives.
The frontend does not reinterpret runtime outcomes.

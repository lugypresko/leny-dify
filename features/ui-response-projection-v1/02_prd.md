# 02_prd.md

## Feature
ui-response-projection-v1

## Goal

Define and implement a stable UI-facing response projection contract so the frontend can render the Lenny timeline consistently on mobile and desktop.

## Product principle

The UI should answer three questions:
1. What did I say?
2. What did Lenny do with it?
3. What state/knowledge now exists because of it?

## Functional requirements

### FR1 â€” Project runtime results into one primary UI state
Each assistant turn must map to exactly one primary_state.

Allowed v1 states:
- normal
- memory_saved
- clarification_needed
- open_loop_created
- recall
- resurface
- approval_required
- error

### FR2 â€” Return UI-facing fields only
The UI contract should expose product semantics, not internal decision-engine detail.

Required output fields:
- assistant_text
- primary_state
- optional_card
- optional_quick_replies
- open_loops_snapshot
- meta

### FR3 â€” Support unified causal timeline
The frontend must be able to render:
- capture item
- assistant_message
- optional merged card for consequence/state
- open loops strip snapshot

### FR4 â€” Use merged cards for simple state changes
In v1, simple consequence + world state are merged into a single card.

Examples:
- Memory saved + known
- Open loop created + open
- Clarification needed + pending
- Approval needed + pending

### FR5 â€” Keep frontend mapping thin
The frontend may map item types to components, but must not reconstruct business meaning from raw engine fields.

### FR6 â€” Preserve meta for debugging and reliability
meta may include:
- trace_id
- idempotency_status
- retryable

## UI output contract (v1)

```json
{
  "assistant_text": "string",
  "primary_state": "normal | memory_saved | clarification_needed | open_loop_created | recall | resurface | approval_required | error",
  "optional_card": {
    "kind": "consequence | recall | resurface | clarification | approval | error",
    "eyebrow": "string",
    "title": "string",
    "body": "string",
    "continuity": "known | pending | open | closed"
  },
  "optional_quick_replies": ["string"],
  "open_loops_snapshot": [
    {
      "id": "string",
      "title": "string",
      "dueLabel": "string"
    }
  ],
  "meta": {
    "trace_id": "string",
    "idempotency_status": "new | replayed",
    "retryable": false
  }
}
```

## Validation requirements

- exactly one valid primary_state is emitted
- assistant_text is always present
- open_loops_snapshot is always an array
- required cards are present only for matching states
- no internal-only engine fields leak into the UI contract

## Out of scope

- visual styling
- animation
- memory business rules
- reminder business rules
- persistence schema design

# Mission Builder Clarification-First Design

**Goal**

Introduce a small `Mission Builder` layer for non-trivial user requests so Lenny clarifies only when materially necessary, summarizes what it understood, and then executes.

**Problem**

The current runtime supports narrow missing-field clarification for reminders and identity, but it does not have a general-purpose pre-execution structure for complex asks. As a result, Lenny can either act too early or respond too loosely on requests like strategy creation, research, and content planning.

**Design Choice**

Adopt a lightweight RePrompter-style pattern:
- clarification-first only when a material field is missing
- one question per turn
- internal structured object before execution
- visible short summary of understanding immediately before execution
- no internal ops or orchestration details exposed to the user

This is not a new runtime platform. It is a narrow mission-structuring stage inside the existing runtime boundary.
Call this layer `Mission Builder`, not planner, orchestrator, or agent manager.

## Scope

In scope for v1:
- detect when a request is non-trivial
- classify a small set of mission types
- build an internal `MissionSpec`
- ask one focused clarification question if a material field is missing
- persist pending mission clarification as a lifecycle separate from reminder clarification
- emit a short summary of what Lenny understood when the mission becomes ready
- execute in the same turn in which the mission becomes ready
- keep the existing UI response contract unchanged

Out of scope for v1:
- multi-agent execution
- scoring visible to the user
- dynamic execution planning across tools
- a new UI primary state
- exposing the full `MissionSpec` in the API contract
- universal schema coverage for every possible mission type

## Core Product Rules

1. Trivial requests do not go through `Mission Builder`.
2. Non-trivial requests do go through `Mission Builder`.
3. Lenny asks only when a material field is missing.
4. Lenny asks one question per turn.
5. Lenny stops asking as soon as the mission is ready.
6. Once enough information exists, Lenny shows a short summary:
   - "What I understand you want"
7. Execution happens in the same turn in which the mission becomes ready.
8. The user never sees internal ops, planner traces, or scoring details.

## MissionSpec

`MissionSpec` is an internal runtime object, not a UI contract object in v1.

V1 mission types only:
- `market_research`
- `marketing_strategy`
- `content_strategy`

V1 fields:
- `mission_type`
- `goal`
- `target_audience`
- `topic`
- `research_goal`
- `channel`
- `constraints`
- `missing_fields`
- `is_ready`

Required fields by mission type:
- `marketing_strategy`
  - `goal`
  - `target_audience`
- `market_research`
  - `topic`
  - `research_goal`
- `content_strategy`
  - `goal`
  - `channel`

Anything else is optional or out of scope for v1.

Example:

```json
{
  "mission_type": "marketing_strategy",
  "goal": "leads",
  "target_audience": "CTOs at SaaS companies with 50-200 employees",
  "topic": null,
  "research_goal": null,
  "channel": null,
  "constraints": [],
  "missing_fields": [],
  "is_ready": true
}
```

## Runtime Flow

### Trivial request

Flow:
- classify request as trivial
- bypass `Mission Builder`
- continue through existing runtime behavior

### Complex request with missing material info

Flow:
- detect complex request
- classify mission type
- build partial `MissionSpec`
- if `missing_fields` is non-empty:
  - persist pending mission clarification
  - ask one focused question
  - project as `clarification_needed`

### Complex request with enough info

Flow:
- detect complex request
- classify mission type
- build ready `MissionSpec`
- emit short summary in `assistant_text`
- execute in the same turn
- remain in `normal` in v1

## State Mapping

No new UI primary state in v1.

Mapping:
- Mission Builder clarification question -> `clarification_needed`
- mission summary plus execution in the ready turn -> `normal`
- later side-effect turns continue to use existing states like `memory_saved` or `open_loop_created`

Reason:
The current UI contract already supports clarification and normal conversational summary. Adding a new state now would expand the projection contract without immediate user value.

## Clarification Policy

Mission clarification is a separate lifecycle from reminder clarification.

They may reuse some persistence mechanics, but they are not the same product flow.

Rules:
- ask only for material blockers
- ask only for the next essential field
- ask one question at a time
- preserve the mission context across turns
- overwrite older pending mission clarification with a newer mission capture
- topic switch cancels pending mission clarification
- timeout expires pending mission clarification with no auto-resume

This should reuse the same persistence pattern already used for pending clarifications, extended with a `clarification_kind` or equivalent discriminator.

## Summary Copy

Once a mission is ready, Lenny should show a concise understanding summary and then continue execution in that same turn.

Pattern:
- no internal reasoning
- no "I analyzed"
- no "I'm initializing"
- no planner or tool references

Example:
- "I understand you want a marketing strategy focused on leads for CTOs at SaaS companies with 50-200 employees."

The summary is not an execution log. It is a user-facing alignment checkpoint embedded in the ready turn.

## Architecture

Add a mission-building layer in runtime:

- `app/runtime.py`
  - detect complex requests
  - classify mission type
  - build or update `MissionSpec`
  - decide whether to clarify, summarize, or execute

- `app/mission_spec.py`
  - `MissionSpec` dataclass
  - parsers/builders for the 3 supported mission types
  - readiness and missing-field evaluation

- existing pending clarification persistence in `app/db.py`
  - extend to support mission clarification context and keep it distinct from reminder clarification

- existing projection layer
  - unchanged contract
  - continues to map `clarification_needed` and `normal`

## Testing Strategy

Add TDD coverage for:
- trivial requests bypassing `Mission Builder`
- complex request with missing goal -> clarification
- complex request with missing audience -> clarification
- complex request with missing research goal -> clarification
- complex request with missing channel -> clarification
- mission readiness after user answers a needed question
- summary plus execution emission when `MissionSpec` becomes ready
- timeout and topic switch behavior for mission clarification
- overwrite behavior for multiple complex captures

## Recommendation

Implement the smallest useful version:
- three mission types only
- one small `MissionSpec`
- one readiness evaluator with explicit required fields
- one pending mission clarification path
- one summary plus execution path

Do not add scoring, orchestration, or new response states in v1.

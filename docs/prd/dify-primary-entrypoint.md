# PRD - Dify as Primary Conversational Entry Point for Lenny

## 1. Problem

Today Lenny has a working Core with memory, open loops, clarifications, and system queries.
But the conversation experience still depends on relatively technical entry points such as Telegram and CLI, which do not provide a sufficiently natural, rich, and flexible conversational product experience for a Personal COS.

Result:

- the interaction still feels too command-like
- it is hard to add natural clarification flows
- the current entry channel constrains UX
- there is still a gap between "good core" and "good conversational product"

## 2. Goal

Make Dify the primary conversational entry point for Lenny, so the user can talk naturally through the Dify chat interface, while Lenny Core in FastAPI remains the sole authority for all business decisions and all business state.

## 3. Product Principle

### Core rule

Dify never owns business state or business decisions.

In practice this means:

- Dify never writes business state directly to the business DB
- Dify never owns dedupe authority
- Dify never decides final intent
- Dify never manages open loop lifecycle
- Dify only receives input, calls Lenny, and renders output

### Architecture rule

Dify is a conversational renderer and workflow shell only.
FastAPI is the sole authority for intent interpretation, clarification semantics, business verdicts, and business side effects.
Dify may collect input and display output, but it must never decide what the input means business-wise.

### Rendering rule

Dify should render decisions, not make decisions.

Operational meaning:

- FastAPI decides
- Postgres commits
- Dify renders

## 4. Proposed Architecture

User -> Dify Chatflow -> FastAPI (`/ingest-message`) -> Postgres -> FastAPI response -> Dify Answer

### Layer responsibilities

#### Dify

- conversational UI
- workflow orchestration
- clarification UX rendering only
- HTTP call to Lenny Core
- optional classifier or extractor for UX only

#### Lenny Core (FastAPI)

- intent authority
- clarification semantics authority
- decision authority
- dedupe authority
- business side effects
- memory and open loop lifecycle
- canonical response contract

#### Postgres

- source of truth
- facts
- open_loops
- interactions
- events
- execution logs
- transaction and uniqueness enforcement

This matches the existing direction: Dify is an orchestration and UI layer only, while Lenny Core remains the center of business meaning and business control.

## 5. Why this change is needed

### Natural conversation

Dify is much better suited for multi-turn chat, clarification UX, chat UI, and workflow UX.

### Preserve deterministic core

Lenny already proves value through memory, open loops, and system queries.
There is no reason to move business logic outward.

### Faster product iteration

UX can improve through Dify without rewriting the Core on every iteration.

### Cleaner future integrations

Dify is already aligned with integrations, HITL, triggers, and marketplace-style plugins.

## 6. Scope

### In scope

- Dify Chatflow as primary UI
- HTTP request from Dify to `POST /ingest-message`
- canonical request and response contract between Dify and Lenny
- answer rendering in Dify
- fallback UX when Lenny is unavailable

### Out of scope

- direct DB writes from Dify
- business memory inside Dify variables
- Dify-owned dedupe
- replacing FastAPI logic
- removing Postgres as source of truth
- advanced autonomous agents

## 7. User stories

- As a user, I want to talk to Lenny through a natural chat interface without thinking in commands.
- As a user, I want Lenny to understand natural messages while staying reliable and without inventing state.
- As a user, I want everything that matters to be kept in the system core, not inside the chat shell.
- As a builder, I want to improve or replace the UI without breaking the Core.

## 8. Functional requirements

### FR1 - Dify Chatflow

The system will provide one minimal Dify chatflow:

- Start or User input
- HTTP Request
- Answer

### FR2 - Canonical request to Lenny

Dify must send a canonical payload to FastAPI with at least:

- `user_id`
- `channel = "dify"`
- `message`
- `conversation_id`
- `idempotency_key`

Example:

```json
{
  "user_id": "dify:user-123",
  "channel": "dify",
  "message": "Remind me to follow up with Yaniv tomorrow",
  "conversation_id": "conv-456",
  "idempotency_key": "dify:conv-456:msg-001"
}
```

### FR3 - Canonical response from Lenny

FastAPI must return a full response envelope.
Dify must render this envelope and must not infer business meaning from a partial response.

Minimum envelope:

```json
{
  "verdict": "EXECUTE|RESPOND|CLARIFY|REJECT",
  "intent": "string",
  "result": {
    "response": "string"
  },
  "clarification": {
    "required": false,
    "question": null,
    "clarification_id": null
  },
  "side_effects_applied": [],
  "idempotency": {
    "key": "string",
    "replayed": false
  }
}
```

Dify shows only `result.response` to the user, while using the rest of the envelope for rendering and control flow.

### FR4 - Clarification semantics

All clarification semantics are owned by FastAPI.
This includes:

- whether clarification is required
- what exact clarification question should be asked
- whether the clarification resolved the ambiguity
- whether execution may continue after clarification

Dify may render a clarification prompt and return the user’s answer, but it must not decide when clarification is needed or when it is sufficient.

### FR5 - No business state in Dify

Dify must not hold binding business state:

- no facts
- no open loops
- no business decisions
- no dedupe state

### FR6 - Write safety

Duplicate-write prevention and partial-write prevention are owned by FastAPI plus Postgres.
All business writes must execute under transaction boundaries and uniqueness constraints.
Dify must be treated as a potentially retrying caller and must never be relied upon for deduplication, idempotency, or write safety.

### FR7 - Failure behavior

If Lenny Core is unavailable:

- Dify returns a safe fallback response
- no partial business write is allowed
- no business meaning may be invented inside Dify

## 9. Non-functional requirements

### Single source of truth

All business truth lives in Lenny Core plus Postgres only.

### Deterministic business behavior

Dify may help with conversation UX, but all business side effects must be accepted only through FastAPI.

### Observability

Every interaction arriving through Dify must be observable through interactions and execution logs as needed.
The authoritative audit trail remains in Lenny Core and Postgres, not in Dify memory.

### Backward compatibility

- the existing Core must not break
- CLI may remain as a harness
- Telegram may remain as deprecated or fallback until removal

## 10. API contract

### Request

`POST /ingest-message`

```json
{
  "user_id": "dify:user-123",
  "channel": "dify",
  "message": "Remind me to follow up with Yaniv tomorrow",
  "conversation_id": "conv-456",
  "idempotency_key": "dify:conv-456:msg-001"
}
```

### Response

```json
{
  "verdict": "EXECUTE",
  "intent": "open_loop_create",
  "result": {
    "response": "Open loop created."
  },
  "clarification": {
    "required": false,
    "question": null,
    "clarification_id": null
  },
  "side_effects_applied": ["open_loop_created"],
  "idempotency": {
    "key": "dify:conv-456:msg-001",
    "replayed": false
  }
}
```

This endpoint is the primary contract between Dify and Lenny Core.

## 11. Definition of Done

The feature is done when:

- the user can hold a conversation through the Dify web app
- Dify sends every message to FastAPI through HTTP Request
- FastAPI decides intent, clarification, and verdict, and stores state in Postgres
- Dify only renders the returned envelope
- there are no business writes from Dify
- five core flows work end-to-end through Dify:
  - `memory_write`
  - `memory_query`
  - `open_loop_create`
  - `open_loop_query`
  - `system_query`
- if FastAPI fails, Dify returns a safe fallback
- clarification flows are driven by FastAPI semantics, not by Dify logic
- duplicate requests do not create duplicate business writes

## 12. Risks

### Responsibility leakage

The most critical risk: Dify starts holding state or decisions.

### Contract drift

The payload shape between Dify and FastAPI changes silently.

### UX dependence on Dify

The conversation UX may improve, but the Core must remain independently meaningful and removable from the shell.

### Retry-induced write bugs

If idempotency or transaction handling is weak, retries from Dify can create duplicate or partial writes.

## 13. Working assumptions / operating rules

- Dify owns conversation UX, not business meaning
- Lenny owns truth
- Postgres owns state durability
- FastAPI owns business semantics
- Dify can be removed without changing business meaning
- clarification meaning is decided only by FastAPI
- Dify renders decisions, not decisions-by-inference

## 14. Recommended implementation order

- build minimal Dify chatflow
- connect HTTP Request to `/ingest-message`
- map `sys.query` to `message`
- render `result.response` in Answer
- support clarification rendering from the returned envelope
- run five E2E acceptance scenarios

Only then add:

- classifier or extractor for UX
- richer clarification flows
- optional integrations

This phase is done when:

- Dify web app is usable
- five acceptance scenarios pass
- Core behavior is unchanged
- there is no responsibility leakage
- Telegram is no longer required for primary usage

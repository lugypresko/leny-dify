# Lenny COS FastAPI Design

## Goal

Build a new personal COS runtime in `lenny defy/` using:

- Telegram
- Dify
- Lenny Core (FastAPI)
- Postgres

The new project should reuse and adapt as much proven logic as possible from `openmemory/`, while establishing a cleaner `FastAPI`-first architecture and making `lenny defy/` the new source of truth.

## Product Direction

Lenny is a personal Chief of Staff runtime for one user.

The system should:

- capture facts and preferences
- manage open loops
- support decisions
- assemble relevant context
- respond reliably through Dify and Telegram

The guiding rule remains:

- the model interprets
- the system decides
- the code executes

## Core Architectural Decision

The target runtime architecture is:

```text
Telegram
  ->
Dify
  ->
Lenny Core (FastAPI)
  ->
Postgres
```

`Dify` is the orchestration and interface layer.

`Lenny Core` is the authoritative runtime for:

- intent classification
- decision logic
- context assembly
- open loop lifecycle
- memory write rules
- persistence coordination

`Postgres` is the system of record.

## Reuse Strategy

The project will follow a reuse-first migration strategy.

### New Source Of Truth

`lenny defy/` becomes the only project where new implementation happens.

### Donor Codebase

`openmemory/` is treated as a donor for domain logic, rules, and behavior.

We should preferentially reuse and adapt:

- intent classification logic
- facts-first query logic
- truth resolution rules
- open-loop lifecycle rules
- memory write semantics
- existing behavior tests worth porting

### What Not To Copy Directly

We should not copy the current Supabase Edge Function runtime shape as-is.

Specifically, we should avoid carrying over:

- Supabase Edge Function entrypoints
- route structure tied to `query-thoughts` and `ingest-thought`
- deployment assumptions specific to Supabase Functions
- transport code coupled to the old runtime

### Dify Repositories

The following repositories are external integration references, not the place for new Lenny product logic:

- `dify-main/`
- `dify-official-plugins-main/`
- `dify-plugin-daemon-main/`

They remain upstream/reference codebases.

## Runtime Design

The core runtime inside `Lenny Core` will contain:

- `intent classifier`
- `decision engine`
- `context assembler`
- `open loop engine`
- `thoughts`

### Thoughts

`Thoughts` is explicitly defined as:

- append-only
- memory log only
- not the main working store for context assembly
- not the main retrieval source for runtime answers

This means the runtime will have separate write and read paths.

### Write Path

When a user message creates memory or changes operational state, the system may:

- write to operational read models
- append an event/log record to `thoughts`

### Read Path

Runtime retrieval and context assembly should operate primarily on structured read models, not by reading `thoughts` directly.

## Project Structure

The new project should use a `FastAPI`-first structure:

```text
lenny defy/
  app/
    api/
    core/
    db/
    schemas/
    domains/
      intents/
      decisions/
      context/
      open_loops/
      thoughts/
      facts/
  tests/
  docs/
    plans/
```

### Directory Responsibilities

- `app/api`: FastAPI routes and request/response wiring
- `app/core`: configuration, logging, dependency setup
- `app/db`: persistence models, repositories, migrations glue
- `app/schemas`: Pydantic schemas
- `app/domains/intents`: normalization and classification
- `app/domains/decisions`: decision engine and decision policies
- `app/domains/context`: context assembly against read models
- `app/domains/open_loops`: operational loop lifecycle
- `app/domains/thoughts`: append-only memory logging
- `app/domains/facts`: fact extraction and fact retrieval
- `tests`: behavior and API verification

## Data Flow

Primary flow:

1. Telegram or Dify sends a message to `POST /ingest-message`
2. The message is normalized
3. The `intent classifier` determines the intent
4. The `context assembler` fetches relevant structured context
5. The `decision engine` determines the system action
6. Domain engines persist state changes
7. `thoughts` is appended when memory logging is required
8. The response payload is returned to Dify or Telegram

The runtime should preserve a strict separation:

- operational state is queried from structured tables
- append-only memory is logged in `thoughts`

## Data Model

### Required Tables For v1

- `users`
- `interactions`
- `facts`
- `entities`
- `open_loops`
- `thoughts`
- `execution_logs`

### Table Roles

#### `users`

Maps the single-user runtime identity and channel identity.

Expected fields:

- `id`
- `external_channel`
- `external_user_id`
- `created_at`

#### `interactions`

Stores inbound and outbound message history plus runtime decisions.

Expected fields:

- `id`
- `user_id`
- `channel`
- `direction`
- `message_text`
- `intent`
- `decision`
- `created_at`

#### `facts`

Structured truth-like memory used for runtime retrieval and context assembly.

Expected fields:

- `id`
- `user_id`
- `subject`
- `predicate`
- `value`
- `confidence`
- `source_interaction_id`

#### `entities`

Canonical entities used for linking and open-loop matching.

Expected fields:

- `id`
- `user_id`
- `entity_key`
- `display_name`
- `entity_type`

#### `open_loops`

Operational system of record for active work and decisions.

Expected fields:

- `id`
- `user_id`
- `title`
- `loop_type`
- `status`
- `horizon`
- `entity_key`
- `waiting_for`
- `due_at`
- `updated_at`

#### `thoughts`

Append-only log of memory-oriented events and derived thoughts.

Expected fields:

- `id`
- `user_id`
- `kind`
- `content`
- `source_interaction_id`
- `created_at`

#### `execution_logs`

Audit trail for execution attempts, failures, and tool actions.

## Decision Modeling

In v1, decisions are not a separate table.

They are represented as:

- rows in `open_loops`
- with `loop_type = decision`

This is intentional.

A dedicated `decisions` table is deferred until decision-specific lifecycle, analytics, or history requirements justify a separate model.

## Boundaries

### Telegram

Telegram is a thin transport adapter only.

Its responsibilities:

- receive message payloads
- identify the user/channel
- forward messages to the core
- deliver final responses

### Dify

Dify is the orchestration, workflow, and HITL layer.

Its responsibilities:

- chat interface
- workflow execution
- schedule triggers
- human approval steps
- calling `Lenny Core` over HTTP

Dify is not the source of truth.

### Lenny Core

Lenny Core is the only authority for:

- runtime intent decisions
- state transitions
- memory write policy
- context composition
- open-loop state

### Postgres

Postgres is the persistence authority.

It stores:

- structured runtime state
- memory read models
- append-only thoughts
- execution and interaction logs

## Approaches Considered

### Option 1: Reuse-First Migration

Create a clean `FastAPI` project in `lenny defy/` and selectively copy or adapt useful logic from `openmemory/`.

Pros:

- preserves proven behavior
- avoids rewriting everything
- keeps the new structure clean

Cons:

- requires deliberate mapping from old structure to new domains

### Option 2: Fork-And-Prune

Copy a large part of `openmemory/` and then reshape it.

Pros:

- faster at the very beginning

Cons:

- high risk of dragging old structure and old assumptions into the new core

### Option 3: Full Greenfield

Build everything from scratch and reuse almost nothing.

Pros:

- cleanest in theory

Cons:

- wastes existing domain work
- slower
- more regression risk

### Recommendation

Choose Option 1.

It provides the right balance between speed, control, and architectural clarity.

## Migration Strategy

Recommended sequence:

1. create the new `FastAPI` project skeleton
2. define Pydantic schemas and persistence boundaries
3. port intent classification behavior
4. port facts-first and truth-resolution behavior
5. port open-loop lifecycle behavior
6. add append-only `thoughts` logging
7. integrate `POST /ingest-message`
8. wire Dify and Telegram adapters

This order keeps business behavior ahead of transport and integration concerns.

## Verification Strategy

The implementation should be behavior-first.

### Domain Tests

Add tests for:

- intent classification
- facts-first retrieval
- truth resolution outcomes
- open-loop creation and updates
- stale handling
- decision loops using `loop_type = decision`
- append-only `thoughts` behavior

### API Tests

Add tests for:

- `POST /ingest-message`
- request validation
- response contract shape
- persistence side effects

### Success Conditions

v1 is successful when:

- incoming messages are classified reliably
- structured operational state is persisted correctly
- `thoughts` is appended without becoming the live query store
- open loops are queryable and updateable deterministically
- Dify can call the core over HTTP with a stable response contract

## Open Follow-Ups For Implementation Planning

The design intentionally leaves implementation-level details for the plan:

- exact FastAPI package bootstrap
- exact repository/ORM choice
- exact migration tool choice
- exact endpoint surface beyond `POST /ingest-message`
- test database strategy

These should be decided in the implementation plan, not in this design.

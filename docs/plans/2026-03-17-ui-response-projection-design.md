# UI Response Projection Design

**Goal:** Add a new UI-facing endpoint and projection layer that returns a stable `UIResponse` contract without changing the existing `/ingest-message` API.

## Product Decision

The existing ingest API stays intact for backward compatibility.
The static UI shell moves to a new contract and stops inferring product state from legacy `verdict` and `intent` fields.

The backend becomes the single owner of UI-facing state projection.

## Scope

This design covers:

- a new UI response contract in Python
- a backend projection layer from runtime output to `UIResponse`
- a new UI-specific endpoint
- adapter interfaces for memory and open loop access
- updating the static UI shell to consume the new contract

This design does not cover:

- replacing the legacy `/ingest-message` API
- Dify orchestration
- OpenClaw runtime adoption
- cron/event ingress
- multi-agent routing

## Architecture

The architecture becomes:

- runtime logic in `app/runtime.py`
- UI contract models in `app/contracts/ui_response.py`
- projection logic in `app/projection/ui_projection.py`
- storage interfaces in `app/adapters/`
- UI-serving route in `app/ui.py`
- UI-facing message endpoint in `app/main.py`
- static UI shell in `app/static/ui/`

The new endpoint calls `process_message(...)`, receives `RuntimeResult`, and immediately projects its first-class `RuntimeOutcome` into `UIResponse`.
The frontend renders `UIResponse` directly and does no business inference.

## Contract Design

The new response contract contains:

- `assistant_text`
- `primary_state`
- `optional_card`
- `optional_quick_replies`
- `open_loops_snapshot`
- `meta`

The canonical rules and examples live under:

- [04_mapping_rules.md](/c:/Users/longy/itay-workspace/leny-dify/features/ui-response-projection-v1/04_mapping_rules.md)
- [05_response_examples.md](/c:/Users/longy/itay-workspace/leny-dify/features/ui-response-projection-v1/05_response_examples.md)

## Runtime Policy

Runtime-enabled in v1:

- `normal`
- `memory_saved`
- `clarification_needed`
- `open_loop_created`
- `error`

Schema-only in v1:

- `recall`
- `resurface`

Blocked in v1:

- `approval_required`

If runtime would require approval in v1, the projection returns `error`.

## Projection Rules

The projection layer is deterministic.

Inputs:

- `RuntimeOutcome`
- `trace_id`
- optional adapter access for open loop snapshot lookup

Outputs:

- `UIResponse`

The projection layer owns:

- state mapping
- card generation
- quick reply generation
- `open_loops_snapshot`
- `meta`

The projection layer does not own:

- intent classification
- decision making
- persistence writes

## Adapter Strategy

Introduce thin interfaces first:

- `BaseAdapter`
- `MemoryStoreAdapter`
- `OpenLoopStoreAdapter`

The initial concrete implementation can wrap existing functions in `app.db`.
This keeps the projection layer decoupled from storage details and makes later integrations cheaper.

## Endpoint Strategy

Keep:

- `POST /ingest-message`

Add:

- `POST /ui/message`

The new endpoint uses the same request payload shape as ingest for now, minimizing frontend transport changes.
Only the response shape changes.

## Frontend Strategy

The static UI shell remains in:

- [index.html](/c:/Users/longy/itay-workspace/leny-dify/app/static/ui/index.html)
- [styles.css](/c:/Users/longy/itay-workspace/leny-dify/app/static/ui/styles.css)
- [app.js](/c:/Users/longy/itay-workspace/leny-dify/app/static/ui/app.js)

The frontend will:

- send messages to `/ui/message`
- stop reading `verdict`, `intent`, `result.response`
- render directly from `primary_state`, `optional_card`, `optional_quick_replies`, and `open_loops_snapshot`

## Error Handling

If runtime or projection fails:

- return `error` contract when failure is domain-safe and expected
- let FastAPI return HTTP 500 for unexpected infrastructure errors

The UI should still be able to render an `error` state without custom branching.

## Testing Strategy

Test at three levels:

- contract model validation
- projection unit tests by runtime scenario
- API tests for the new endpoint

Frontend verification should focus on:

- rendering each runtime-enabled state
- quick replies for clarification
- snapshot updates for open loop creation
- replayed idempotent responses

## Migration Plan

Phase 1:

- add contract models
- add adapters
- add projection layer
- add new endpoint

Phase 2:

- switch `app.js` to the new endpoint and contract
- keep old endpoint untouched

Phase 3:

- add tests and polish copy

## Risks

- runtime output must expose a first-class `RuntimeOutcome` so projection does not infer from legacy `intent` and `decision`
- current UI shell contains legacy normalization assumptions that must be removed cleanly
- current storage access is function-based, so adapter introduction must stay minimal and not trigger unnecessary refactors

## Status

Implemented on March 17, 2026:
- `/ui/message`
- `UIResponse` contract
- adapter interfaces
- deterministic projection over `RuntimeOutcome`
- clarification lifecycle hardening
- local UI progress UX (`Understood -> Analyzed -> Ready|Completed`)

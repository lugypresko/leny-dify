# Lenny Architecture: Iron Rules

This file documents the strict, non-negotiable rules of the Lenny architecture. These rules must govern any future feature expansion, refactors, or integrations.

## 1. Dify Boundaries (State & Decisions)

**Rule: Dify NEVER owns business state or business decisions.**

In practice, this strictly means:

- **No DB Writes**: Dify does not write to the business DB directly.
- **No Deduplication**: Dify does not perform authoritative dedupe (Lenny Core guards the DB).
- **No Intent Classification**: Dify does not decide the final intent.
- **No Loop Management**: Dify does not manage the open loop lifecycle.
- **Workflow Scope**: Dify is strictly an orchestration pipe. It maps input → calls Lenny's APIs → returns output.

*Violation of this rule forces state drift and splits the source of truth.*

## 2. Intent Families Baseline (v1.1)

**Rule: The set of supported Intent Families is locked.**

The core logic must only handle these 5 families. No new intents should be added without an explicit architectural review.

1. **Memory**: `memory_write`, `memory_query`.
2. **Open Loops**: `open_loop_create`, `open_loop_query`, `open_loop_close`.
3. **System Queries**: `date_query`, `time_query`, `weekday_query`, `help_query`.
4. **Clarification**: Intent-specific requests for more detail (currently `CLARIFY`).
5. **Fallback**: `general_chat` (mapped to `RESPOND`).

*Any new family must be implemented as a separate iteration with focused testing to prevent regression or "intent creep".*

## 3. Intent Routing Matrix

**Rule: Explicit outcomes for every intent category.**

| Intent Category | Decision | Business Side Effects | Response Type |
| :--- | :--- | :--- | :--- |
| **Supported** (e.g., `memory_write`) | `STORE` / `EXECUTE` | Write to `facts` / `open_loops` | Confirmation |
| **Clarification** | `CLARIFY` | None (Interaction only) | Question |
| **System Queries** | `RESPOND` | None (Interaction only) | Deterministic Data |
| **Unsupported** (Future) | `RESPOND` | None | "Not yet supported" |
| **Fallback** (`general_chat`) | `RESPOND` | None | Generic Default |

- **Rule**: If a message cannot be mapped to a Supported or System Query family, it MUST default to `general_chat`.
- **Rule**: No business write (Fact/Loop) can occur if the decision is `RESPOND`.

## 4. Data Retention & Access Policy

**Rule: Store minimal evidence, strictly for audit and core function.**

### 4.1 What is stored

- **Interactions**: Full text of incoming/outgoing messages (required for context and debug).
- **Facts/Loops**: Active business state (required for Lenny's purpose).
- **Thoughts/Logs**: Truncated evidence (~30 chars) of internal reasoning/tool calls.
- **Raw Payloads**: NOT stored by default (controlled by `SAVE_RAW_PAYLOADS`).

### 4.2 Retention Periods (v1 Policy)

- **Active State** (Facts/Loops): Persistent until manually resolved (Loops) or until system reset.
- **Audit Logs** (Interactions/Thoughts): Valid for the lifecycle of the MVP. Future versions will implement a 30-day rolling purge for non-business interactions.

### 4.3 Access

- **System**: Programmatic access only via authenticated Webhook/API.
- **Admin**: Manual access to `/admin/stats` (requires `ADMIN_SECRET`) or direct DB access (internal only).

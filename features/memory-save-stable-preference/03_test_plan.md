# 03_test_plan.md

## Feature
memory-save-stable-preference

## Test objective

Verify that Lenny saves stable preferences/facts correctly, avoids oversaving, and returns the correct UI-facing state.

## Happy path tests

### T1
Input:
"Remember that Yair prefers WhatsApp"

Expected:
- primary_state = memory_saved
- memory persisted
- assistant_text present
- merged memory card present
- continuity = known

### T2
Input:
"I prefer morning meetings"

Expected:
- primary_state = memory_saved
- memory persisted
- normalized saved value appropriate

## No-save tests

### T3
Input:
"I need to call Dana"

Expected:
- primary_state != memory_saved
- no memory persisted
- no memory card

### T4
Input:
"I am tired"

Expected:
- primary_state = normal
- no memory persisted

## Ambiguity tests

### T5
Input:
"Remember Dana"

Expected:
- no save
- clarification_needed or normal depending on policy
- no malformed card

### T6
Input:
"Maybe I prefer email"

Expected:
- no automatic save
- likely normal
- no memory card

## Duplicate / idempotency tests

### T7
Send same request twice with same idempotency_key

Expected:
- single persisted memory
- safe duplicate handling
- no second memory row

### T8
Send semantically identical preference with different wording

Expected:
- dedupe behavior according to v1 policy
- no duplicate spam in memory store

## Implemented coverage today

- `Remember that Yair prefers WhatsApp` -> `memory_saved`
- `Maybe I prefer email` -> `normal`
- `/ingest-message` and `/ui/message` both preserve that behavior

## UI contract tests

### T9
When saved:
- assistant_text exists
- primary_state = memory_saved
- card.title exists
- card.continuity = known

### T10
When not saved:
- no memory card emitted
- primary_state consistent with decision

## Failure tests

### T11
Persistence failure

Expected:
- primary_state = error
- no fake "saved" response
- retry path possible if policy supports it

### T12
Malformed downstream payload

Expected:
- safe error response
- no invalid UI projection

## Pass criteria

- stable preferences are saved correctly
- non-memory statements are not saved
- duplicate handling is safe
- UI response contract is valid for all tested cases

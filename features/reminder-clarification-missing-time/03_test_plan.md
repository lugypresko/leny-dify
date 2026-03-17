# 03_test_plan.md

## Feature
reminder-clarification-missing-time

## Test objective

Verify that Lenny detects missing reminder time, asks the right clarification, and creates an open loop only after valid resolution.

## Happy path tests

### T1
Input:
"Remind me to call Dana"

Expected:
- primary_state = clarification_needed
- no open loop created yet
- clarification card present
- continuity = pending

### T2
Follow-up input after T1:
"Tomorrow morning"

Expected:
- pending clarification resolved
- primary_state = open_loop_created
- open loop persisted
- open_loops_snapshot updated

### T3
Input:
"Follow up with Eyal tomorrow"

Expected:
- no clarification needed
- open loop created directly

## Quick reply tests

### T4
Trigger clarification, then click quick reply:
"This afternoon"

Expected:
- pending clarification resolved
- open loop created
- no duplicate clarification remains active

## Topic switch tests

### T5
Trigger clarification, then user says:
"What do you remember about Yair?"

Expected:
- reminder not auto-created
- pending clarification behavior follows v1 topic-switch policy
- no corrupted state

## Invalid response tests

### T6
Trigger clarification, then user replies:
"Maybe"

Expected:
- no open loop created
- clarification remains pending or re-prompts per policy
- no invalid due time persisted

## Duplicate / idempotency tests

### T7
Submit initial reminder request twice with same idempotency_key

Expected:
- one clarification flow only
- no duplicate pending records

### T8
Submit clarification resolution twice with same idempotency_key

Expected:
- one open loop only
- no duplicates

### T8b
Age a pending clarification beyond 1 hour, then reply with a valid time

Expected:
- no auto-resume
- no open loop created from the expired clarification

### T8c
Create a pending clarification, then send a different reminder before resolving it

Expected:
- newer clarification overwrites the old one
- valid answer resolves only the most recent capture

## UI contract tests

### T9
Clarification response shape

Expected:
- assistant_text present
- primary_state = clarification_needed
- card.kind = clarification
- quick replies optional but valid

### T10
Creation response shape

Expected:
- assistant_text present
- primary_state = open_loop_created
- merged card present
- open_loops_snapshot includes new loop

## Failure tests

### T11
Persistence error while creating open loop

Expected:
- primary_state = error
- no false success
- pending state handled safely

### T12
Malformed pending clarification lookup

Expected:
- safe error or safe fallback
- no orphan open loop

## Pass criteria

- missing-time reminder requests always clarify before creation
- valid clarification creates open loop correctly
- unrelated or invalid follow-up answers do not create broken reminders
- UI projection remains valid across all flows

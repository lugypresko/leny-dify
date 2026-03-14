# Telegram Direct E2E Checklist

Telegram is not considered connected until this checklist is completed with real results.

## Scenario 1: Memory Write

- Telegram input: `I like pizza` / `אני אוהב פיצה`
- Telegram output: `Stored memory.`
- DB side effects: Row added to `facts` table (Predicate: `likes`). Row added to `thoughts` (Kind: `memory_write`). `interaction` logged.
- Verdict: PASS ✅

## Scenario 2: Memory Query

- Telegram input: `Do I like pizza?` / `מה אני אוהב לשתות?`
- Telegram output: `Yes, you like pizza.` / `tea`
- DB side effects: Intent classified as `memory_query`, resolved against `facts` table. `interaction` logged.
- Verdict: PASS ✅

## Scenario 3: Open Loop Create

- Telegram input: `Remind me to call John today`
- Telegram output: `Open loop created.`
- DB side effects: Row added to `open_loops` (Status: `open`). Row added to `open_loop_events` (Type: `created`).
- Verdict: PASS ✅

## Scenario 4: Clarification Case

- Telegram input: `remind me to call john` (No time specified via exact matching regex tokens)
- Telegram output: `Need more detail to create the open loop.`
- DB side effects: Intent classified as `open_loop_create`, decision resolved to `CLARIFY`. No loops created in DB.
- Verdict: PASS ✅

## Scenario 5: Open Loop Query

- Telegram input: `What's open?` / `מה פתוח`
- Telegram output: `Open: remind me to call John today`
- DB side effects: Fetched `open` status rows from `open_loops`.
- Verdict: PASS ✅

## Scenario 6: Open Loop Close (Added Feature)

- Telegram input: `I finished call John` / `סיימתי call John`
- Telegram output: `Marked as done: remind me to call John today`
- DB side effects: Matched subset string, updated `open_loops` row to `resolved`. Row added to `open_loop_events` (Type: `resolved`).
- Verdict: PASS ✅

# Dify Primary Entrypoint E2E Scenarios

## Required scenarios

1. `memory_write`
Input: `Remember that Yair prefers WhatsApp`
Expected: verdict applies write semantics and persists one fact

2. `memory_query`
Input: `What do you remember about Yair?`
Expected: response comes from FastAPI and Dify renders it without extra business logic

3. `open_loop_create`
Input: `Remind me to call Dana tomorrow`
Expected: one open loop is created and duplicate replay does not create a second loop

4. `open_loop_query`
Input: `What is open?`
Expected: open loops are listed from Core state

5. `system_query`
Input: `What day is it today?`
Expected: deterministic response with no business side effects

## Clarification scenario

Input: `Remind me to call Yaniv`
Expected:

- verdict is `CLARIFY`
- clarification question is produced by FastAPI
- Dify only renders the returned question

## Failure scenario

If FastAPI is unavailable:

- Dify shows safe fallback
- no business write is attempted
- no partial state is committed

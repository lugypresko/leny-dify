# 03_ui_states.md

## Purpose

Define the canonical user-visible UI states for v1 and separate backend contract states from local UI-only presentation states.

## Contract-backed primary states

These map directly to `UIResponse.primary_state`.

## 1. normal

### Meaning
The turn completed without creating memory, creating an open loop, or asking for clarification.
This also covers the Mission Builder ready turn, where Lenny shows a short summary of what it understood and continues in the same turn.

### UI
- user capture appears in the timeline
- assistant text appears without a state card
- composer remains available for the next turn

### v1 examples
- plain conversational answer
- first-turn identity question like `היי. אני לני. איך תרצה שאפנה אליך?`
- personalized greeting after a preferred name is already known
- Mission Builder summary like `Here's what I understand: you want a marketing strategy for CTOs in SaaS focused on lead generation.`

## 2. clarification_needed

### Meaning
Lenny needs one missing detail before it can continue safely.

### UI
- assistant clarification text
- clarification card
- optional quick replies
- pending continuity styling

### v1 example
- missing time for a reminder
- missing goal for a Mission Builder request

## 3. open_loop_created

### Meaning
A reminder, task, or follow-up open loop was created successfully.

### UI
- assistant confirmation text
- consequence card
- open loop appears in `open_loops_snapshot`

## 4. memory_saved

### Meaning
A stable fact or preference was saved.

### UI
- assistant confirmation text
- consequence card with normalized memory title
- known continuity styling

### Rule
Do not use this for ambiguous or unstable statements.

## 5. error

### Meaning
The system could not complete the request safely.

### UI
- short clear error text
- error card
- retry path where relevant

### Rule
No technical traces. No fake success.

## Local UI-only progress chain

This progress chain does not come from the backend contract.

### Understood
- shown immediately after the user capture is added
- confirms that Lenny received the message

### Analyzed
- shown while Lenny is checking or reasoning about the next safe step
- must not reveal internal ops, tools, or routing

### Ready
- shown for turns that end in a response or clarification
- indicates that Lenny has a safe next visible result

### Completed
- shown for turns that end in a successful memory save or open-loop creation
- indicates that the action already happened

### v1 rule
- local UI state only
- not part of `UIResponse.primary_state`
- no backend field added for it
- one progress row updates in place rather than streaming internal steps

Mission Builder uses the same local progress row as other turns; it does not add a separate progress state.

## Schema-visible future states

These exist in the response contract and frontend renderer, but are not runtime-enabled in v1.

### recall
- renderer-ready
- fixture/test-only in v1

### resurface
- renderer-ready
- fixture/test-only in v1

### approval_required
- exists in contract
- runtime-blocked in v1
- flows that need approval map to `error` until approval support exists

## State priority

One turn maps to one visible state transition.

Priority for contract-backed states:
1. error
2. clarification_needed
3. open_loop_created
4. memory_saved
5. normal

The local progress chain sits outside this priority order.

## v1 implementation rule

The UI must render one primary visible backend state per turn, and may layer local presentation progress like `Understood`, `Analyzed`, `Ready`, and `Completed` without changing the backend contract.

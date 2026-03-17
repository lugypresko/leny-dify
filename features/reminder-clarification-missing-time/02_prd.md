# 02_prd.md

## Feature
reminder-clarification-missing-time

## Goal

Enable Lenny to detect reminder/follow-up requests with missing time information, ask a focused clarification, and create an open loop only once enough detail is available.

## User stories

1. As a user, I want to say "Remind me to call Dana" and get a short clarification instead of a bad reminder.
2. As a user, I want Lenny to make it easy to answer with quick replies where appropriate.
3. As a user, I want the reminder/open loop to be created only after the missing detail is resolved.

## Functional requirements

### FR1 â€” Detect reminder/follow-up intent
The system must identify when a message is asking for:
- reminder
- follow-up
- future commitment capture

### FR2 â€” Detect missing time
If the request lacks a due time/date window required by v1 policy, the system must not create the open loop yet.

### FR3 â€” Ask focused clarification
Return:
- assistant_text or clarification prompt
- primary_state = clarification_needed
- quick replies when available and appropriate

Example:
- "Tomorrow morning"
- "This afternoon"

### FR4 â€” Persist pending clarification state
The system must keep enough state to know:
- which capture triggered the clarification
- what field is missing
- what pending object is being completed

### FR5 â€” Resolve clarification
When the user responds with a valid answer:
- link response to pending clarification
- create open loop
- return success result

### FR6 â€” Avoid accidental creation
Do not create a reminder/open loop if:
- user changes topic
- answer is unrelated
- clarification expires or is cancelled per policy

## Inputs

Required:
- user_id
- conversation_id
- message
- idempotency_key

Optional:
- trace_id
- channel
- timestamp

## Outputs

### Missing time
- assistant_text
- primary_state = clarification_needed
- card:
  - kind = clarification
  - eyebrow = "Clarification needed"
  - title = missing field label
  - continuity = pending
  - quick replies optional

### Reminder created after clarification
- assistant_text
- primary_state = open_loop_created
- merged consequence/state card
- open_loops_snapshot updated

### Plain conversation
- if the message is unrelated to pending clarification and policy chooses topic switch

### Error
- assistant_text
- primary_state = error

## Clarification policy (v1)

Clarify when:
- reminder/follow-up intent is strong
- due timing is missing

Do not clarify when:
- request already includes enough time
- message is clearly not a reminder
- policy explicitly routes elsewhere

Lifecycle policy finalized today:
- only one active clarification per user
- pending clarification TTL = 1 hour
- valid time answer resolves to `open_loop_created`
- invalid answer stays `clarification_needed`
- topic switch soft-cancels the pending clarification
- a new reminder capture overwrites the older pending clarification
- expired clarification does not auto-resume

## Edge cases

- user responds with "tomorrow"
- user responds with unrelated message
- user submits quick reply
- same reminder sent twice
- pending clarification exists and user starts a different task
- malformed date text
- retry after timeout

## Non-functional requirements

- deterministic first
- LLM only if intent or time phrase is ambiguous
- one missing-field clarification at a time in v1
- mobile-friendly quick replies

## Out of scope

- recurring reminders
- multiple pending reminder drafts
- calendar integration
- rich scheduling UI

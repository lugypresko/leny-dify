# 02_prd.md

## Feature
memory-save-stable-preference

## Goal

Enable Lenny to detect and save stable personal preferences/facts from natural language, then return a clear UI-ready outcome.

## User stories

1. As a user, I want to say "Remember that Yair prefers WhatsApp" and have Lenny store it as memory.
2. As a user, I want Lenny to confirm when something was saved.
3. As a user, I do not want casual or temporary statements to become memory automatically.
4. As a user, I want future recall to use saved memory consistently.

## Functional requirements

### FR1 â€” Accept free-text input
The feature receives a natural-language message from the user.

### FR2 â€” Determine whether the statement is a stable preference/fact
The system must classify whether the statement is:
- stable preference/fact worth saving
- not memory
- ambiguous

### FR3 â€” Save only when criteria are met
If the statement qualifies as stable memory:
- persist memory
- deduplicate against existing matching memory when possible
- keep provenance to the originating interaction

### FR4 â€” Produce UI-facing result
If memory is saved, return:
- assistant_text
- primary_state = "memory_saved"
- merged card with saved fact/preference
- updated metadata if needed

If no save occurs, return:
- assistant_text
- primary_state = "normal"

If ambiguous, return:
- assistant_text
- primary_state = "clarification_needed" only if clarification is justified

### FR5 â€” Avoid oversaving
Do not save:
- ephemeral intentions
- one-off tasks
- unclear statements
- conversational filler
- unstable mood statements unless explicitly framed as stable preference/fact

## Decision policy (v1)

Likely save:
- "Remember that Yair prefers WhatsApp"
- "I prefer morning meetings"
- "Dana hates phone calls"
- "I usually want updates by email"

Likely do not save:
- "I need to call Dana"
- "Maybe I prefer email"
- "I am tired"
- "Can you remind me tomorrow"

Clarify only when:
- the sentence strongly suggests memory intent but lacks clarity
- the subject or preference is too incomplete to store safely

## v1 implementation status

Implemented today:
- `Remember that Yair prefers WhatsApp` style inputs are classified as memory writes
- stable preference facts can be extracted from that pattern and returned as `memory_saved`
- obviously unstable phrasing like `Maybe I prefer email` stays `normal`
- preferred form of address can be captured after a first-turn greeting and reused later

Not fully implemented yet:
- semantic dedupe across near-duplicate memory statements
- conflict resolution between later contradictory memories
- clarification path for borderline memory candidates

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

### Success: memory saved
- assistant_text
- primary_state = memory_saved
- card:
  - kind = consequence
  - eyebrow = "Memory saved"
  - title = normalized saved memory
  - continuity = known

### Success: plain conversation
- assistant_text
- primary_state = normal
- no card

### Success: clarification needed
- assistant_text
- primary_state = clarification_needed
- clarification card / quick replies only if needed

### Error
- assistant_text
- primary_state = error
- retryable metadata if applicable

## Edge cases

- same memory submitted twice
- minor wording differences for the same memory
- "remember" phrasing used for non-memory request
- statement about another person vs user preference
- statement with unclear subject
- conflicting later memory

## Non-functional requirements

- deterministic first where possible
- small LLM call only when ambiguity exists
- idempotent save behavior
- UI contract stable and minimal

## Out of scope

- editing saved memory
- deleting memory
- conflict resolution UI
- ranking multiple memories

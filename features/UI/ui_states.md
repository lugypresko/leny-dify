# 03_ui_states.md

## Purpose

Define the user-visible UI states that must exist in v1 so the product is understandable and trustworthy.

---

## 1. idle

### Meaning
No pending processing.
The conversation is ready for user input.

### UI
- message thread visible
- composer enabled
- no active banner

---

## 2. thinking

### Meaning
Lenny received the message and is processing it.

### UI
- latest user message appears immediately
- typing/thinking indicator shown
- composer may remain enabled, but no duplicate submit for same message

### Notes
Must not look frozen.
Must distinguish from error.

---

## 3. needs_clarification

### Meaning
Lenny cannot safely create memory/action/decision without one missing detail.

### UI
- assistant clarification message
- optional quick replies
- pending item visually linked to the clarification

### Examples
- missing time
- missing person
- ambiguous target
- unclear whether save vs remind vs ask

---

## 4. action_created

### Meaning
A task, reminder, or follow-up open loop was successfully created.

### UI
- assistant confirmation message
- action card with concise summary

### Card fields
- title
- due time if known
- target/context if known
- state: open

---

## 5. memory_saved

### Meaning
A stable user fact/preference was saved.

### UI
- assistant confirmation message
- small memory card

### Card fields
- memory sentence
- optional category
- saved indicator

### Rule
Do not overuse this state.
Not every sentence becomes memory.

---

## 6. error

### Meaning
The system could not complete the request.

### UI
- short clear error message
- retry path where relevant

### Rule
No technical traces.
No fake confidence.

---

## 7. partial_result

### Meaning
Lenny completed part of the task but not all of it.

### UI
- partial completion message
- what succeeded
- what is still missing
- next step if applicable

### Examples
- message understood, but action not created
- some data retrieved, but not all
- answer returned with limited confidence due to missing state

---

## Additional derived states worth supporting in v1 UI

### approval_required
Meaning:
An external or sensitive action needs explicit user confirmation.

UI:
- concise action summary
- confirm / cancel buttons

### related_memory_found
Meaning:
No exact memory exists, but a related memory may help.

UI:
- cautious wording
- related memory snippet
- no hard claim

### no_match
Meaning:
No relevant memory or action found.

UI:
- simple negative response
- invite user to clarify or provide info

---

## State priority

If multiple states are possible, show in this priority order:

1. error
2. approval_required
3. needs_clarification
4. partial_result
5. action_created
6. memory_saved
7. idle

Reason:
blocking states must dominate informative states.

---

## v1 implementation rule

Every assistant turn in the UI should map to one primary visible state, even if backend metadata contains more than one event.

The UI must not force the user to infer system state from plain text alone.
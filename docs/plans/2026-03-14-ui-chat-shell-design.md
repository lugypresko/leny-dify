# UI Unified Causal Timeline Design

**Goal:** Build a mock-first primary UI for Lenny where the main screen answers three questions only: what I just said, what Lenny did with it, and what knowledge or state now exists because of it.

## Product Decision

The main screen is not a summary screen and not a dashboard.

The structure is:

- `Lenny`
- `Unified Causal Timeline`
- `Composer`
- `Open Loops Strip`

This screen must not introduce a fixed summary block above the timeline.

## Core UX Rule

The timeline is the source of truth of the story.
The open loops strip is a snapshot of the present.

The user should read the screen as:

`I said something -> Lenny did something -> now something exists`

## Scope

This design covers:

- main screen layout
- unified timeline item model
- cards for system-relevant state transitions
- continuity states inside cards
- composer placement
- bottom open loops strip
- mock-first interaction model

This design does not cover:

- dashboard summaries
- a dedicated memory browser
- a separate frontend toolchain
- authentication
- admin or analytics views

## Recommended Approach

Serve a small static UI from the existing FastAPI app and keep all conversation transport behind a `chatService` interface.

Why this approach:

- the repo is currently Python-only
- the UI can be reshaped around the new timeline model without adding a frontend stack first
- mock-first development is still possible while preserving the final product semantics
- live API integration remains a transport swap rather than a rendering rewrite

## Screen Architecture

The screen is composed of:

- `Header`: one short `Lenny` heading
- `UnifiedTimeline`: one ordered stream of causal items
- `Composer`: message input and submit action
- `OpenLoopsStrip`: a small horizontal snapshot of current open loops

The timeline owns narrative order.
The strip does not explain why things happened. It only shows what is open now.

## Timeline Item Model

The timeline contains visible event items only:

- `capture_item`
- `assistant_message`
- `consequence_item`
- `recall_item`
- `resurface_item`
- `error_item`
- `approval_item`
- `clarification_item`

### Rules

- `assistant_message` is plain text only
- cards appear only on system-relevant state transitions or structured recall/resurface moments
- the timeline is a single list, not grouped into separate sections

## Continuity Model

`continuity` is not a timeline item.

It is a semantic state displayed inside cards only:

- `known`
- `open`
- `pending`
- `closed`

This keeps the screen readable:

- items explain what happened
- continuity states explain what now exists

## Item Semantics

### `capture_item`

Represents what the user just said.
This is the start of each causal chain.

### `assistant_message`

Represents plain assistant text when no structured system moment is needed.
It does not carry a card.

### `consequence_item`

Represents a meaningful system action or decision such as:

- memory saved
- open loop created
- clarification needed
- approval required

This item may render a structured card with continuity state.

### `recall_item`

Represents a structured memory recall moment.
This is not just normal assistant text. It is a system-relevant retrieval event.

### `resurface_item`

Represents an item that returns into attention, such as an open loop being brought back into focus.

### `error_item`

Represents a failed system moment.
It should be explicit, human-readable, and never pretend success.

### `approval_item`

Represents a sensitive or externally consequential step that requires user confirmation.

### `clarification_item`

Represents a missing-detail block that prevents safe progress.
This is a system event, not just a line of text.

## Card Model

Cards exist only for:

- `consequence_item`
- `recall_item`
- `resurface_item`
- `error_item`
- `approval_item`
- `clarification_item`

Each card should show the relevant continuity state when applicable.

Examples:

- `known` on saved or recalled memory
- `open` on a created follow-up or reminder
- `pending` on clarification or approval waiting states
- `closed` on a completed or resolved loop

## Layout Behavior

### Header

- simple `Lenny` heading
- no fixed summary or dashboard metrics

### Unified Timeline

- one chronological stream
- visually grouped by causal chain, but still a single list
- newest events appended at the bottom
- automatic scroll to bottom after submit and after system response unless the user has intentionally scrolled away

### Composer

- placed below the timeline
- primary action is send
- Enter sends
- submit is disabled while a duplicate request is in flight

### Open Loops Strip

- placed below the composer
- compact horizontal snapshot
- shows current open loops only
- does not replace the timeline narrative

## Mock-First Interaction Model

The first implementation uses a mock `chatService` that returns normalized timeline events.

For each user submit:

1. append a `capture_item`
2. show temporary processing feedback
3. append one or more result items:
   - `assistant_message`
   - `consequence_item`
   - `recall_item`
   - `clarification_item`
   - `error_item`
4. update the `Open Loops Strip` if current open state changed

## Normalized Client Model

The client should normalize mock and live responses into one timeline-facing structure:

```js
{
  timeline: [
    {
      id: "evt-1",
      type: "capture_item" | "assistant_message" | "consequence_item" | "recall_item" | "resurface_item" | "error_item" | "approval_item" | "clarification_item",
      text: "string",
      card: null | {
        kind: "consequence" | "recall" | "resurface" | "error" | "approval" | "clarification",
        continuity: null | "known" | "open" | "pending" | "closed",
        title: "string",
        body: "string",
        actions: []
      }
    }
  ],
  openLoops: [
    {
      id: "loop-1",
      title: "Call Dana",
      dueLabel: "Tomorrow"
    }
  ]
}
```

## Error Handling

Supported failure modes:

- network error
- timeout
- malformed response

Behavior:

- render an explicit `error_item`
- preserve prior timeline context
- offer retry where it is meaningful
- never fabricate a continuity state on failure

## API Integration Path

After mock validation, replace the mock adapter with an HTTP-backed adapter that calls `/ingest-message`.

The adapter should translate response envelopes into timeline items and card states.
The UI must not invent business meaning from partial response data.

## Testing Strategy

Verification must cover:

- each timeline item type
- continuity states inside cards
- timeline ordering after submit
- retry and failure behavior
- open loops strip updates
- Enter-to-send
- disabled state during in-flight work
- mobile layout

## Success Criteria

The design is successful when:

- the screen reads as a single causal story
- the user can tell what they said, what Lenny did, and what now exists
- `assistant_message` remains plain text
- structured cards appear only for system-relevant moments
- the open loops strip acts as present-state snapshot, not narrative replacement

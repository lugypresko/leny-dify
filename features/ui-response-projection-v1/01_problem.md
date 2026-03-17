# 01_problem.md

## Feature
ui-response-projection-v1

## Problem

Lenny's runtime may think in internal terms such as:
- intent
- decision
- side effects
- persistence outcome
- clarification state

But the UI does not need internal engine semantics.
The UI needs a stable product-facing response contract.

Without a UI projection layer:
- frontend logic becomes complex
- backend internals leak into rendering
- state mapping drifts
- cards become inconsistent
- mobile and desktop behavior become harder to keep aligned

## Who is this for

Primary user:
- the Lenny end user, who needs a simple and trustworthy timeline
Secondary user:
- the development team, which needs a stable contract between runtime and UI

## Why this matters

This feature is what prevents the frontend from becoming a second decision engine.

It is also what makes the timeline coherent:
- what was said
- what Lenny did
- what now exists

## User value

The user sees a stable, understandable result every time, regardless of runtime complexity behind the scenes.

## Core product question

How should runtime outcomes be projected into a small set of UI-facing states and renderable blocks?

## Non-goals

This feature does not solve:
- visual styling
- animation
- memory business rules
- reminder business rules
- persistence schema design

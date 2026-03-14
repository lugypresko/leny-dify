# PRD - Decision Spine Hardening for Lenny

## 1. Goal

Build a strict decision flow for conversational inputs by separating signal generation from policy and verdict selection.

Target pipeline:

Input
-> Proposal Builder
-> Verdict Engine
-> Runtime / Renderer

## 2. Core Principles

- Builder proposes
- Engine selects
- clarify is action-only
- knowledge ambiguity falls back to general_chat
- unknown_action lives under action
- typed signals only
- candidate_missing_fields belong to Builder
- final_missing_fields belong to Engine
- path legality overrides local score

## 3. Intent Topology

The intent graph is hierarchical, not flat.

```text
INTENT ROOT
|
|-- action
|   |
|   |-- time_based_action
|   |   |-- reminder
|   |   `-- follow_up
|   |
|   |-- capture_action
|   |   `-- task_capture
|   |
|   `-- unknown_action
|
|-- knowledge
|   |-- memory_write
|   `-- memory_query
|
`-- chat
    `-- general_chat
```

## 4. Proposal Builder Boundary

The Proposal Builder is a signal generation layer only.

It may emit:
- root candidates
- path candidates
- leaf candidates
- extracted fields
- candidate_missing_fields
- typed evidence signals
- score distributions

It must not emit:
- final_root
- final_branch
- final_leaf
- final_intent_family
- verdict
- should_clarify
- fallback_to_chat
- unsupported_reason
- final_missing_fields
- clarification_question
- capability_decision
- freeform notes or rationale

## 5. Verdict Engine Boundary

The Verdict Engine is the only policy authority.

It owns:
- final root selection
- final branch selection
- final leaf selection
- confidence sufficiency policy
- score margin policy
- ambiguity policy
- semantic conflict policy
- capability gating
- legal path resolution
- verdict selection
- final missing field selection

## 6. Policy Rules

### Chat

If final_root resolves to `chat`, verdict = `general_chat`.

### Knowledge

Knowledge has no clarify in v1.

If root resolves to `knowledge` and no single supported knowledge leaf can be selected with sufficient confidence, verdict = `general_chat`.

Unsupported in knowledge is reserved only for clearly unsupported knowledge operations.

### Action

Clarify is allowed only in action flows.

If multiple supported action leaves remain viable and no explicit policy resolves them, verdict = `clarify`.

If input is action-like but no supported action leaf can be legally selected, the path resolves through `unknown_action`, and verdict = `unsupported`.

## 7. Path Legality Rule

Path legality overrides local score.

A higher-scoring local candidate must not win if its full path is illegal by policy.

The Engine must validate:
- root legality
- branch legality
- leaf legality
- capability legality
- verdict legality

## 8. Selection Sequence

The Engine must apply policy in this order:

1. validate legal root candidates
2. select final root
3. validate legal branch candidates under final root
4. validate legal leaf candidates under final root and branch
5. apply capability policy
6. apply confidence and margin policy
7. apply ambiguity policy
8. derive final missing fields
9. emit final verdict

## 9. Success Criteria

- runtime executes only when verdict = supported
- clarify is emitted only through the Verdict Engine
- knowledge ambiguity falls back to general_chat
- action ambiguity does not silently auto-pick by default
- new families can be added by extending the graph and capability policy without scattering decision logic

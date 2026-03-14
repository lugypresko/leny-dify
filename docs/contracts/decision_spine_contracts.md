# Decision Spine Contracts

## Purpose

This document defines the authoritative contract boundary between:

- Proposal Builder
- Verdict Engine

The system is locked on the following principles:

- Builder proposes
- Engine selects
- clarify is action-only
- knowledge ambiguity falls back to general_chat
- unknown_action lives under action
- typed signals only
- candidate_missing_fields belong to Builder
- final_missing_fields belong to Engine
- path legality overrides local score

---

## 1. Decision Boundary

### Proposal Builder
The Proposal Builder is an inference layer only.

It may:
- produce root candidates
- produce path candidates
- produce candidate leaves
- extract typed fields
- emit typed evidence signals
- compute candidate-level incompleteness

It must not:
- choose final root
- choose final path
- choose final intent family
- apply ambiguity policy
- apply confidence sufficiency policy
- apply capability policy
- return verdict

### Verdict Engine
The Verdict Engine is the only policy authority.

It owns:
- final root selection
- final path selection
- final leaf selection
- confidence sufficiency policy
- score margin policy
- ambiguity policy
- semantic conflict policy
- capability gating
- verdict selection
- final missing fields

---

## 2. Intent Topology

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

### Locked Rules

unknown_action is under action

general_chat is under chat

clarify is not a family or leaf

clarify is a verdict only

## 3. Proposal Contract

### 3.1 Purpose

Proposal is the Builder output.
It is advisory only.
It is not executable.
It is not authoritative for final routing.

### 3.2 Required Fields

raw_text: string

root_candidates: map<string, float>

path_candidates: array<PathCandidate>

leaf_candidates: map<string, float>

extracted_fields: map<string, any>

candidate_missing_fields: map<string, array<string>>

evidence: EvidenceSignals

### 3.3 PathCandidate Shape

Each PathCandidate must contain:

root: string

branch: string | null

leaf: string

score: float

Example:

```json
{
  "root": "action",
  "branch": "time_based_action",
  "leaf": "follow_up",
  "score": 0.68
}
```

### 3.4 Typed evidence signals

Evidence must be typed and schema-bound only.

Allowed evidence categories:

Boolean signals

is_imperative

has_time_reference

has_person_target

has_memory_phrase

has_question_form

has_recall_verb

has_store_verb

Enum signals

time_reference_kind: none | absolute | relative

target_kind: none | person | topic | object

utterance_mode: chat_like | action_like | knowledge_like | mixed

Array signals

matched_keywords: string[]

matched_patterns: string[]

Optional numeric signals

root_score_margin: float | null

leaf_score_margin: float | null

### 3.5 Builder forbidden fields

The Proposal Builder must not emit any of the following:

final_root

final_branch

final_leaf

final_intent_family

verdict

should_clarify

is_supported

fallback_to_chat

unsupported_reason

final_missing_fields

clarification_question

capability_decision

freeform notes

freeform rationale

freeform explanation

freeform builder_reason

### 3.6 candidate_missing_fields

candidate_missing_fields must be candidate-scoped, not global.

Example:

```json
{
  "follow_up": ["due_at"],
  "reminder": ["due_at"],
  "memory_write": []
}
```

This field is advisory only.
It does not determine verdict by itself.

## 4. Verdict Contract

### 4.1 Purpose

Verdict is the only authoritative routing output.
Only Verdict may drive runtime behavior.

### 4.2 Required Fields

final_root: action | knowledge | chat

final_branch: string | null

final_leaf: string

verdict: supported | unsupported | general_chat | clarify

reason: string

final_missing_fields: string[]

clarification_question: string | null

### 4.3 Verdict rules

runtime execution is allowed only when verdict = supported

clarify is action-only

general_chat never executes runtime action

unsupported never executes runtime action

if final_root = action and no supported legal leaf can be selected,
and the remaining action path resolves to unknown_action,
the verdict must be unsupported

## 5. Engine-owned policy

The following policy is owned exclusively by the Verdict Engine:

sufficient confidence threshold

margin between top candidates

ambiguity threshold

semantic conflict evaluation

capability gating

legal path resolution

verdict selection

final missing field selection

### Explicit Rule

A score is evidence.
A threshold decision is policy.
Therefore, thresholds belong to the Engine, not the Builder.

## 6. Knowledge policy

### Locked rules

knowledge has no clarify in v1

if root resolves to knowledge and no legal leaf wins clearly between memory_write and memory_query, fallback is general_chat

unsupported in knowledge is reserved only for clearly unsupported knowledge operations

### Summary

knowledge ambiguity -> general_chat

no knowledge clarify in v1

## 7. Action policy

### Locked rules

clarify is allowed only in action flows

if multiple supported action leaves remain viable and no explicit policy resolves them, return clarify

unknown_action is used when input is action-like but no supported action leaf can be legally selected

### Summary

action incompleteness -> possible clarify

action ambiguity -> possible clarify

action-like but unmappable -> unknown_action then unsupported

## 8. Path legality rule

Path legality overrides local score.

This is an authoritative system rule.

A higher-scoring local candidate must not win if its full path is illegal by policy.

### Meaning

The Engine must not select based on leaf score alone.
It must validate the full path:

root legality

branch legality

leaf legality

capability legality

verdict legality

### Example

A leaf with score 0.74 must lose to a leaf with score 0.66 if:

the higher path is unsupported

the higher path violates capability rules

the higher path is semantically illegal under current policy

### Locked statement

path legality > local score

## 9. Root selection rule

The Builder may return multiple root candidates with scores.

Example:

```json
{
  "action": 0.62,
  "knowledge": 0.55,
  "chat": 0.08
}
```

The Engine must choose exactly one final_root.

The Builder must never collapse root competition into a final root decision.

## 10. Selection sequence

The Engine must apply policy in this order:

validate legal root candidates

select final root

validate legal branch candidates under final root

validate legal leaf candidates under final root/branch

apply capability policy

apply confidence and margin policy

apply ambiguity policy

derive final missing fields

emit final verdict

## 11. Final locked principles

Builder proposes

Engine selects

clarify is action-only

knowledge ambiguity -> general_chat

unknown_action is under action

typed signals only

candidate_missing_fields belong to Builder

final_missing_fields belong to Engine

path legality overrides local score

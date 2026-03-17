# 05_response_examples.md

## Feature
ui-response-projection-v1

## Purpose

Provide canonical UI-facing JSON examples for every contract `primary_state`.

These examples are normative for response shape and field usage.
They must stay aligned with `04_mapping_rules.md`.

If a state does not have an example here, it is not ready for implementation.

---

## 1. normal

### Runtime status in v1
Runtime-enabled

```json
{
  "assistant_text": "I understood that as plain conversation.",
  "primary_state": "normal",
  "open_loops_snapshot": [],
  "meta": {
    "trace_id": "trc_001",
    "idempotency_status": "new",
    "retryable": false
  }
}
```

### Mission Builder ready turn

```json
{
  "assistant_text": "Here's what I understand: you want a marketing strategy for CTOs in SaaS focused on lead generation.",
  "primary_state": "normal",
  "open_loops_snapshot": [],
  "meta": {
    "trace_id": "trc_001b",
    "idempotency_status": "new",
    "retryable": false
  }
}
```

---

## 2. memory_saved

### Runtime status in v1
Runtime-enabled

```json
{
  "assistant_text": "Got it. I will treat that as a stable preference.",
  "primary_state": "memory_saved",
  "optional_card": {
    "kind": "consequence",
    "eyebrow": "Memory saved",
    "title": "Yair prefers WhatsApp",
    "body": "This preference is now available for future recall.",
    "continuity": "known"
  },
  "open_loops_snapshot": [],
  "meta": {
    "trace_id": "trc_002",
    "idempotency_status": "new",
    "retryable": false
  }
}
```

---

## 3. clarification_needed

### Runtime status in v1
Runtime-enabled

```json
{
  "assistant_text": "When should I remind you to call Dana?",
  "primary_state": "clarification_needed",
  "optional_card": {
    "kind": "clarification",
    "eyebrow": "Clarification needed",
    "title": "Missing time",
    "body": "I need one more detail before I create this reminder.",
    "continuity": "pending"
  },
  "optional_quick_replies": [
    "Tomorrow morning",
    "This afternoon"
  ],
  "open_loops_snapshot": [],
  "meta": {
    "trace_id": "trc_003",
    "idempotency_status": "new",
    "retryable": false
  }
}
```

### Mission Builder clarification

```json
{
  "assistant_text": "What's the goal?",
  "primary_state": "clarification_needed",
  "optional_card": {
    "kind": "clarification",
    "eyebrow": "Clarification needed",
    "title": "Missing goal",
    "body": "I need one more detail before I can shape this mission.",
    "continuity": "pending"
  },
  "open_loops_snapshot": [],
  "meta": {
    "trace_id": "trc_003b",
    "idempotency_status": "new",
    "retryable": false
  }
}
```

---

## 4. open_loop_created

### Runtime status in v1
Runtime-enabled

```json
{
  "assistant_text": "Done. I created that reminder.",
  "primary_state": "open_loop_created",
  "optional_card": {
    "kind": "consequence",
    "eyebrow": "Open loop created",
    "title": "Call Dana",
    "body": "This reminder is now active.",
    "continuity": "open"
  },
  "open_loops_snapshot": [
    {
      "id": "loop_001",
      "title": "Call Dana",
      "dueLabel": "Tomorrow morning"
    }
  ],
  "meta": {
    "trace_id": "trc_004",
    "idempotency_status": "new",
    "retryable": false
  }
}
```

---

## 5. recall

### Runtime status in v1
Schema-visible but runtime-disabled

This state exists for contract completeness and frontend readiness.
Live runtime must not return it in v1.

```json
{
  "assistant_text": "You told me that Yair prefers WhatsApp.",
  "primary_state": "recall",
  "optional_card": {
    "kind": "recall",
    "eyebrow": "Recall",
    "title": "Yair prefers WhatsApp",
    "body": "This is a previously saved memory.",
    "continuity": "known"
  },
  "open_loops_snapshot": [],
  "meta": {
    "trace_id": "trc_005",
    "idempotency_status": "new",
    "retryable": false
  }
}
```

---

## 6. resurface

### Runtime status in v1
Schema-visible but runtime-disabled

This state exists for contract completeness and frontend readiness.
Live runtime must not return it in v1.

```json
{
  "assistant_text": "Bringing this back to the top of your list.",
  "primary_state": "resurface",
  "optional_card": {
    "kind": "resurface",
    "eyebrow": "Resurfaced",
    "title": "Follow up with Eyal",
    "body": "This open loop still needs attention.",
    "continuity": "open"
  },
  "open_loops_snapshot": [
    {
      "id": "loop_014",
      "title": "Follow up with Eyal",
      "dueLabel": "Today"
    }
  ],
  "meta": {
    "trace_id": "trc_006",
    "idempotency_status": "new",
    "retryable": false
  }
}
```

---

## 7. approval_required

### Runtime status in v1
Schema-visible but policy-blocked

This state exists for contract completeness and frontend readiness.
Live runtime must not return it in v1.

```json
{
  "assistant_text": "Please confirm before I send this message.",
  "primary_state": "approval_required",
  "optional_card": {
    "kind": "approval",
    "eyebrow": "Approval needed",
    "title": "Send message to Dana",
    "body": "This action has an external side effect and needs confirmation.",
    "continuity": "pending"
  },
  "optional_quick_replies": [
    "Confirm",
    "Cancel"
  ],
  "open_loops_snapshot": [],
  "meta": {
    "trace_id": "trc_007",
    "idempotency_status": "new",
    "retryable": false
  }
}
```

---

## 8. error

### Runtime status in v1
Runtime-enabled

```json
{
  "assistant_text": "I could not complete that request safely.",
  "primary_state": "error",
  "optional_card": {
    "kind": "error",
    "eyebrow": "Something went wrong",
    "title": "Request not completed",
    "body": "Please try again or rephrase the request.",
    "continuity": "pending"
  },
  "open_loops_snapshot": [],
  "meta": {
    "trace_id": "trc_008",
    "idempotency_status": "new",
    "retryable": true
  }
}
```

---

## Edge Cases

### 9. replayed idempotent response

```json
{
  "assistant_text": "Done. I created that reminder.",
  "primary_state": "open_loop_created",
  "optional_card": {
    "kind": "consequence",
    "eyebrow": "Open loop created",
    "title": "Call Dana",
    "body": "This reminder is now active.",
    "continuity": "open"
  },
  "open_loops_snapshot": [
    {
      "id": "loop_001",
      "title": "Call Dana",
      "dueLabel": "Tomorrow morning"
    }
  ],
  "meta": {
    "trace_id": "trc_009",
    "idempotency_status": "replayed",
    "retryable": false
  }
}
```

### 10. empty snapshot remains valid

```json
{
  "assistant_text": "Nothing is currently open.",
  "primary_state": "normal",
  "open_loops_snapshot": [],
  "meta": {
    "trace_id": "trc_010",
    "idempotency_status": "new",
    "retryable": false
  }
}
```

### 11. approval-required runtime request maps to error in v1

```json
{
  "assistant_text": "That action is not supported yet.",
  "primary_state": "error",
  "optional_card": {
    "kind": "error",
    "eyebrow": "Action unavailable",
    "title": "Approval flow not available",
    "body": "This request cannot continue until approval support exists.",
    "continuity": "pending"
  },
  "open_loops_snapshot": [],
  "meta": {
    "trace_id": "trc_011",
    "idempotency_status": "new",
    "retryable": false
  }
}
```

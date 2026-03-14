# Dify Chatflow Rules

## Core Rule

Dify should render decisions, not make decisions.

## Allowed Responsibilities

- chat UI
- HTTP request to Lenny
- answer rendering
- clarification prompt rendering from the returned envelope
- safe fallback rendering when Lenny is unavailable

## Forbidden Responsibilities

- writing business state directly
- storing facts in Dify variables
- storing open loops in Dify variables
- dedupe authority
- intent inference that overrides FastAPI
- clarification sufficiency decisions
- retry safety or idempotency ownership

## Minimal Flow

1. User input
2. HTTP request to `/ingest-message`
3. Render `result.response`
4. If `clarification.required=true`, render `clarification.question`
5. If FastAPI is unavailable, render safe fallback only

## Review Checklist

- no node performs direct DB writes
- no node stores binding business memory
- no branch infers business meaning outside the FastAPI envelope
- no retry rule assumes duplicate protection inside Dify

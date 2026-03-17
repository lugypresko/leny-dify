# 01_problem.md

## Feature
memory-save-stable-preference

## Problem

Lenny must help the user preserve stable personal facts and preferences without forcing the user into a manual data entry workflow.

Today, when a user says something like:
- "Remember that Yair prefers WhatsApp"
- "I prefer morning meetings"
- "Dana hates phone calls"

the system may either:
- ignore it
- over-save it
- save it inconsistently
- save unstable statements as memory

This creates a trust problem.
The user does not know what Lenny actually remembers, and Lenny may later recall the wrong things.

## Who is this for

Primary user:
- a busy professional using Lenny as a personal continuity assistant
- expects natural language input
- wants reliable memory without manual organization

## Why this matters

If Lenny cannot reliably save stable preferences and facts:
- the user will stop trusting memory
- future recall becomes weak
- the assistant feels like chat, not continuity

## User value

The user can say something once in natural language and trust that:
- Lenny knows when it is worth saving
- the memory is stored consistently
- the memory can be recalled later

## Core product question

When should Lenny treat a natural-language statement as a stable preference/fact worth saving to memory?

## Non-goals

This feature does not solve:
- reminder creation
- open loop management
- general note-taking
- bulk memory editing
- memory search UI

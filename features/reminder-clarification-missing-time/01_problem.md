# 01_problem.md

## Feature
reminder-clarification-missing-time

## Problem

Users often ask Lenny for reminders or follow-ups without giving enough scheduling detail.

Examples:
- "Remind me to call Dana"
- "Follow up with Eyal"
- "Remind me about the proposal"

If Lenny creates a reminder without enough information, the reminder may be useless.
If Lenny fails silently, the user loses trust.
If Lenny asks long or vague follow-up questions, the interaction becomes annoying.

## Who is this for

Primary user:
- a busy person capturing follow-ups quickly
- often writing from mobile
- expects short, intelligent clarification only when needed

## Why this matters

Missing-time clarification is one of the core interactions that separates:
- a continuity assistant
from
- a chat UI that just echoes back text

## User value

The user can quickly express intent in natural language and trust that:
- Lenny will detect missing scheduling detail
- Lenny will ask one focused question
- Lenny will create the open loop only after enough information exists

## Core product question

How should Lenny handle reminder/follow-up requests when the due time is missing?

## Non-goals

This feature does not solve:
- recurring reminder logic
- timezone-heavy scheduling UX
- calendar writes
- external notification delivery
- full reminder management UI

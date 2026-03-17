# 02_ui_prd.md

## Product goal

Create a minimal, high-trust conversational UI for Lenny that allows the user to:
- send free-text messages
- see Lenny's response
- understand whether something was saved, created, or needs clarification
- view relevant open loops
- confirm sensitive actions

## Main UI decision

v1 primary interface:
- chat-first UI
- with lightweight supporting panels/cards
- not a dashboard-heavy product

Reason:
chat is the main input surface, but chat alone is not enough for trust.
The user needs visible state around the conversation.

## Main screen

The first screen is the Chat screen.

It contains:
1. message thread
2. composer input
3. response status area
4. contextual cards below/alongside messages when relevant

Optional side panel on desktop only:
- Open Loops list

No multi-panel enterprise layout in v1.

## What the user sees besides messages

The user may also see:
- clarification prompts
- memory saved cards
- action created cards
- open loop cards
- approval/confirmation prompts
- error or partial result notices

The user should not see:
- raw reasoning
- internal routing
- model/provider info
- system logs
- confidence scores unless translated into UX language

## Core user journeys

### 1. Ask / chat
User writes a message.
Lenny answers naturally.
If no special state is triggered, the conversation stays as normal chat.

On first contact, if Lenny does not yet know how to address the user:
- Lenny asks one short personal question
- example: `היי. אני לני. איך תרצה שאפנה אליך?`
- once answered, the preferred form of address is saved and reused later

### 2. Save memory
User says a stable fact or preference.
Lenny confirms memory save visibly.
UI shows a small memory card.

### 3. Create open loop / reminder / follow-up
User expresses a future commitment or follow-up.
Lenny creates an open loop or asks for clarification if time/target is missing.
UI shows action/open-loop card.

### 4. Clarification flow
If the user request is incomplete or ambiguous, Lenny asks a focused clarification question.
UI presents:
- clarification message
- optional quick reply buttons

Identity clarification follows the same general product rule of asking only when needed, but in v1 it is rendered as a `normal` conversational turn rather than `clarification_needed`.

Mission Builder clarification is a separate lifecycle from reminder clarification.
In v1 it supports only three mission types:
- `marketing_strategy` with required fields `goal` and `target_audience`
- `market_research` with required fields `topic` and `research_goal`
- `content_strategy` with required fields `goal` and `channel`

Mission Builder asks one question per turn and only for the next missing essential field.
When the mission becomes ready, Lenny shows a short "what I understand" summary and continues in the same turn.

### 5. Query memory
User asks what Lenny knows.
Lenny answers from stored memory.
If exact memory is unavailable but related memory exists, Lenny responds cautiously.

### 6. Approval flow
If an action is sensitive or has an external side effect, Lenny asks for explicit approval.
UI shows:
- action summary
- confirm / cancel options

## Components

### Required
- chat thread
- text composer
- send button
- local progress indicator using:
  - `Understood`
  - `Analyzed`
  - `Ready`
  - `Completed`
- clarification prompt block
- memory card
- action/open-loop card
- confirmation block
- error block

### Desktop optional
- open loops side panel

### Not required in v1
- activity timeline screen
- separate memory browser
- analytics dashboard
- settings-heavy control center
- multi-agent views
- search screen
- voice UI

## Critical UX rules

- Chat remains the primary interaction model
- State changes must be visible
- Progress must feel alive without exposing internal operations
- Clarifications must be short and specific
- Confirmation is required before risky action
- The UI must never stream raw internal steps, tool calls, or routing details
- The UI must distinguish:
  - message response
  - saved memory
  - created action
  - clarification needed
  - partial result
  - error
- The UI should support a short first-turn identity exchange without making it feel like setup or system onboarding

## Edge cases

- duplicate send
- backend timeout
- partial response returned
- related memory but no exact match
- ambiguous time expressions
- user refreshes page mid-conversation
- action requested but missing required fields
- message received but state creation failed

## What does not enter v1

- timeline / audit viewer
- memory editing console
- bulk open-loop management
- voice input/output
- attachments
- proactive home feed
- agent marketplace
- rich dashboards
- advanced personalization settings

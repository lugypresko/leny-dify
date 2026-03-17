import logging
import json
import re
from dataclasses import dataclass
from datetime import timedelta
from typing import Literal

from app.db import (
    build_open_loop_record,
    create_all,
    create_session,
    delete_pending_clarification,
    find_interaction_by_idempotency_key,
    get_active_pending_clarification,
    has_processed_telegram_update,
    insert_fact,
    insert_interaction,
    insert_open_loop,
    insert_open_loop_event,
    insert_thought,
    list_open_loops,
    mark_open_loop_resolved,
    update_open_loop_due,
    upsert_pending_clarification,
)
from app.decisions import decide
from app.facts import extract_preference_fact, extract_preferred_name, find_preferred_name, is_greeting, resolve_fact_answer_from_db
from app.intents import classify_intent, is_mission_candidate
from app.mission_spec import build_mission_spec

logger = logging.getLogger("lenny.runtime")

DRINK_VALUES = {"coffee", "tea", "water", "juice", "קפה", "תה", "מים", "מיץ"}


RuntimePrimaryState = Literal["normal", "memory_saved", "clarification_needed", "open_loop_created", "error"]


@dataclass
class RuntimeOutcome:
    primary_state: RuntimePrimaryState
    assistant_text: str
    source_message: str
    retryable: bool
    blocked_reason: str | None = None


@dataclass
class RuntimeResult:
    intent: str
    decision: str
    response: str
    interaction_id: int | None = None
    side_effects_applied: list[str] | None = None
    idempotency_key: str | None = None
    replayed: bool = False
    projection_source_message: str | None = None
    outcome: RuntimeOutcome | None = None


TIME_HINT_TOKENS = (
    "tomorrow",
    "today",
    "at ",
    "on ",
    "next ",
    "morning",
    "afternoon",
    "evening",
    "מחר",
    "היום",
    "בשעה",
)
MISSION_REQUIRED_FIELDS = {
    "marketing_strategy": ["goal", "target_audience"],
    "market_research": ["topic", "research_goal"],
    "content_strategy": ["goal", "channel"],
}
MISSION_GOAL_ALIASES = {
    "leads": "leads",
    "lead": "leads",
    "brand": "brand",
    "hiring": "hiring",
    "לידים": "leads",
    "מותג": "brand",
    "גיוס": "hiring",
}
INVALID_CLARIFICATION_ANSWERS = {
    "maybe",
    "not sure",
    "idk",
    "i don't know",
    "later",
    "sometime",
    "כשיהיה זמן",
}
PENDING_CLARIFICATION_TTL = timedelta(hours=1)


def normalize_open_loop_title(message: str) -> str:
    text = message.strip().rstrip(".!?")
    lowered = text.lower()
    if lowered.startswith("remind me to "):
        return text[len("Remind me to ") :]
    if lowered.startswith("i need to "):
        return text[len("I need to ") :]
    if lowered.startswith("need to "):
        return text[len("Need to ") :]
    return text


def looks_like_time_answer(message: str) -> bool:
    lowered = message.lower().strip()
    return any(token in lowered for token in TIME_HINT_TOKENS)


def is_invalid_clarification_answer(message: str) -> bool:
    normalized = message.strip()
    lowered = normalized.lower()
    return lowered in INVALID_CLARIFICATION_ANSWERS or normalized in INVALID_CLARIFICATION_ANSWERS


def build_address_question() -> str:
    return "היי. אני לני. איך תרצה שאפנה אליך?"


def build_personalized_greeting(preferred_name: str) -> str:
    return f"היי {preferred_name}."


def extract_close_search_term(message: str) -> str:
    lowered = message.lower()
    normalized = (
        lowered.replace("mark done", "")
        .replace("i finished", "")
        .replace("i'm done with", "")
        .replace("done with", "")
        .replace("סיימתי את", "")
        .replace("סיימתי", "")
        .replace("חזרתי ל", "")
        .replace("חזרתי", "")
        .replace("בוצע", "")
        .replace("דיברתי עם", "")
        .replace("נפגשתי עם", "")
        .replace("סגור", "")
        .replace("-", " ")
        .strip()
    )

    match = re.search(r"עם\s+([^\s?.!,]+)", message)
    if match:
        return match.group(1).strip().lower()

    match = re.search(r"([^\s?.!,]+)\s+ואני\s+נפגשנו", message)
    if match:
        return match.group(1).strip().lower()

    compact = " ".join(normalized.split())
    return compact


def extract_update_search_term(message: str) -> str:
    match = re.search(r"עם\s+([^\s?.!,]+)", message)
    if match:
        return match.group(1).strip().lower()
    return message.strip().lower()


def extract_update_due_at(message: str) -> str:
    match = re.search(r"ל-([^\s?.!,]+)", message)
    if match:
        return match.group(1).strip()
    return message.strip()


def build_response_text(intent: str, decision: str, message: str) -> str:
    if decision == "STORE":
        return "Stored memory."
    if decision == "CLARIFY":
        return build_clarification_question(intent, message)
    if intent == "open_loop_close":
        return "Not sure which loop to close."
    if intent == "memory_query":
        return "No stored answer yet."
    if intent == "open_loop_query":
        return "No open loops."
    return f"Received: {message}"


def build_clarification_question(intent: str, message: str) -> str:
    if intent == "open_loop_create":
        lowered = message.lower()
        if "schedule" in lowered or "פגישה" in message:
            return "When should I schedule it?"
        if lowered.startswith("remind me to "):
            subject = message[len("Remind me to ") :]
            return f"When should I remind you to {subject}?"
        if message.startswith("תזכיר לי "):
            subject = message[len("תזכיר לי ") :]
            return f"מתי להזכיר לך {subject}?"
        return "When should I remind you?"
    return "Can you clarify what you mean?"


def build_mission_clarification_question(missing_field: str) -> str:
    if missing_field == "goal":
        return "What's the goal?"
    if missing_field == "target_audience":
        return "Who's the audience?"
    if missing_field == "topic":
        return "What's the topic?"
    if missing_field == "research_goal":
        return "What's the research goal?"
    if missing_field == "channel":
        return "Which channel should I focus on?"
    return "What detail is missing?"


def _load_mission_context(pending_clarification) -> dict[str, object]:
    raw_context = pending_clarification.clarification_context or "{}"
    try:
        context = json.loads(raw_context)
    except json.JSONDecodeError:
        context = {}

    if "mission_type" not in context and "task_type" in context:
        context["mission_type"] = context["task_type"]
    return context


def _mission_required_fields(mission_type: str | None) -> list[str]:
    return list(MISSION_REQUIRED_FIELDS.get(mission_type or "", []))


def _normalize_mission_goal(answer: str) -> str:
    normalized = " ".join(answer.strip().split())
    lowered = normalized.lower()
    return MISSION_GOAL_ALIASES.get(normalized, MISSION_GOAL_ALIASES.get(lowered, normalized))


def _update_mission_context(context: dict[str, object], answer: str) -> tuple[dict[str, object], str | None]:
    mission_type = str(context.get("mission_type") or context.get("task_type") or "")
    required_fields = _mission_required_fields(mission_type)
    if not required_fields:
        return context, None

    updated = dict(context)
    current_missing = list(updated.get("missing_fields") or required_fields)
    current_field = current_missing[0] if current_missing else None
    cleaned_answer = " ".join(answer.strip().split())

    if current_field == "goal":
        normalized_goal = _normalize_mission_goal(cleaned_answer)
        updated["goal"] = normalized_goal
    elif current_field in {"target_audience", "topic", "research_goal", "channel"}:
        updated[current_field] = cleaned_answer
    else:
        return updated, build_mission_clarification_question(current_field or "goal")

    next_missing = [field for field in required_fields if not updated.get(field)]
    updated["missing_fields"] = next_missing
    updated["is_ready"] = not next_missing
    return updated, (None if updated["is_ready"] else build_mission_clarification_question(next_missing[0]))


def _build_mission_ready_summary(context: dict[str, object]) -> str:
    mission_type = str(context.get("mission_type") or context.get("task_type") or "mission").replace("_", " ")
    goal = str(context.get("goal") or "").strip()
    target_audience = str(context.get("target_audience") or "").strip()
    topic = str(context.get("topic") or "").strip()
    research_goal = str(context.get("research_goal") or "").strip()
    channel = str(context.get("channel") or "").strip()

    if mission_type == "marketing strategy" and goal and target_audience:
        return f"Here's what I understand: you want a marketing strategy for {target_audience}, focused on {goal}."
    if mission_type == "market research" and topic and research_goal:
        return f"Here's what I understand: you want market research on {topic}, focused on {research_goal}."
    if mission_type == "content strategy" and goal and channel:
        return f"Here's what I understand: you want a content strategy for {channel}, focused on {goal}."

    details = ", ".join(part for part in [goal, target_audience, topic, research_goal, channel] if part)
    if details:
        return f"Here's what I understand: you want a {mission_type} for {details}."
    return f"Here's what I understand: you want a {mission_type}."


def build_runtime_outcome(
    *,
    intent: str,
    decision: str,
    response_text: str,
    source_message: str,
) -> RuntimeOutcome:
    if intent == "approval_required":
        return RuntimeOutcome(
            primary_state="error",
            assistant_text="That action is not supported yet.",
            source_message=source_message,
            retryable=False,
            blocked_reason="approval_required",
        )

    if decision == "STORE":
        return RuntimeOutcome(
            primary_state="memory_saved",
            assistant_text="Got it. I will treat that as a stable preference.",
            source_message=source_message,
            retryable=False,
        )

    if decision == "CLARIFY":
        return RuntimeOutcome(
            primary_state="clarification_needed",
            assistant_text=response_text,
            source_message=source_message,
            retryable=False,
        )

    if intent == "open_loop_create" and decision == "EXECUTE":
        return RuntimeOutcome(
            primary_state="open_loop_created",
            assistant_text="Done. I created that reminder.",
            source_message=source_message,
            retryable=False,
        )

    if intent == "open_loop_update" and decision == "EXECUTE":
        return RuntimeOutcome(
            primary_state="open_loop_created",
            assistant_text="Done.",
            source_message=source_message,
            retryable=False,
        )

    if decision == "ERROR":
        return RuntimeOutcome(
            primary_state="error",
            assistant_text="I could not complete that request safely.",
            source_message=source_message,
            retryable=True,
        )

    return RuntimeOutcome(
        primary_state="normal",
        assistant_text=response_text,
        source_message=source_message,
        retryable=False,
    )


def process_message(
    *,
    database_url: str,
    user_id: str,
    channel: str,
    message: str,
    external_update_id: str | None = None,
    external_message_id: str | None = None,
    external_chat_id: str | None = None,
    external_user_id: str | None = None,
    conversation_id: str | None = None,
    idempotency_key: str | None = None,
    raw_update_json: str | None = None,
) -> RuntimeResult:
    create_all(database_url)
    session = create_session(database_url)
    intent = classify_intent(message)
    decision = decide(intent, message)
    response_text = build_response_text(intent, decision, message)

    logger.info(
        "classify: intent=%s decision=%s user=%s channel=%s",
        intent, decision, user_id, channel,
        extra={"intent": intent, "decision": decision, "user_id": user_id, "channel": channel},
    )

    try:
        replayed_interaction = find_interaction_by_idempotency_key(session, idempotency_key)
        if replayed_interaction is not None:
            source_message = replayed_interaction.message
            return RuntimeResult(
                intent=replayed_interaction.intent,
                decision=replayed_interaction.decision,
                response=replayed_interaction.response,
                interaction_id=replayed_interaction.id,
                side_effects_applied=[],
                idempotency_key=idempotency_key,
                replayed=True,
                projection_source_message=source_message,
                outcome=build_runtime_outcome(
                    intent=replayed_interaction.intent,
                    decision=replayed_interaction.decision,
                    response_text=replayed_interaction.response,
                    source_message=source_message,
                ),
            )

        pending_clarification = get_active_pending_clarification(
            session,
            user_id,
            ttl=PENDING_CLARIFICATION_TTL,
        )

        if channel == "telegram" and has_processed_telegram_update(
            session,
            external_update_id,
            external_message_id,
            external_chat_id,
        ):
            return RuntimeResult(
                intent="duplicate",
                decision="RESPOND",
                response="Duplicate update ignored.",
                interaction_id=None,
                side_effects_applied=[],
                idempotency_key=idempotency_key,
                replayed=True,
                projection_source_message=message,
                outcome=build_runtime_outcome(
                    intent="duplicate",
                    decision="RESPOND",
                    response_text="Duplicate update ignored.",
                    source_message=message,
                ),
            )

        side_effects_applied: list[str] = []
        created_from_pending_clarification = False
        projection_source_message = message
        mission_pending_before_turn = pending_clarification
        if pending_clarification is None and is_mission_candidate(message):
            mission_spec = build_mission_spec(message)
            if mission_spec.missing_fields:
                missing_field = mission_spec.missing_fields[0]
                response_text = build_mission_clarification_question(missing_field)
                upsert_pending_clarification(
                    session,
                    user_id=user_id,
                    conversation_id=conversation_id,
                    original_message=message,
                    question=response_text,
                    missing_field=missing_field,
                    clarification_kind="mission",
                    clarification_context=json.dumps(
                        {
                            "original_message": message,
                            "mission_type": mission_spec.task_type,
                            "task_type": mission_spec.task_type,
                            "goal": mission_spec.goal,
                            "target_audience": mission_spec.target_audience,
                            "topic": None,
                            "research_goal": None,
                            "channel": None,
                            "constraints": mission_spec.constraints,
                            "deliverable": mission_spec.deliverable,
                            "missing_fields": mission_spec.missing_fields,
                            "is_ready": mission_spec.is_ready,
                        }
                    ),
                )
                decision = "CLARIFY"
                pending_clarification = get_active_pending_clarification(
                    session,
                    user_id,
                    ttl=PENDING_CLARIFICATION_TTL,
                )
        if mission_pending_before_turn is not None and mission_pending_before_turn.clarification_kind == "mission":
            if is_mission_candidate(message):
                mission_spec = build_mission_spec(message)
                updated_context = {
                    "original_message": message,
                    "mission_type": mission_spec.task_type,
                    "task_type": mission_spec.task_type,
                    "goal": mission_spec.goal,
                    "target_audience": mission_spec.target_audience,
                    "topic": None,
                    "research_goal": None,
                    "channel": None,
                    "constraints": mission_spec.constraints,
                    "deliverable": mission_spec.deliverable,
                    "missing_fields": mission_spec.missing_fields,
                    "is_ready": mission_spec.is_ready,
                }
                if mission_spec.missing_fields:
                    missing_field = mission_spec.missing_fields[0]
                    next_question = build_mission_clarification_question(missing_field)
                    upsert_pending_clarification(
                        session,
                        user_id=user_id,
                        conversation_id=conversation_id,
                        original_message=message,
                        question=next_question,
                        missing_field=missing_field,
                        clarification_kind="mission",
                        clarification_context=json.dumps(updated_context),
                    )
                    response_text = next_question
                    decision = "CLARIFY"
                    projection_source_message = message
                    pending_clarification = get_active_pending_clarification(
                        session,
                        user_id,
                        ttl=PENDING_CLARIFICATION_TTL,
                    )
                else:
                    delete_pending_clarification(session, user_id)
                    pending_clarification = None
                    response_text = _build_mission_ready_summary(updated_context)
                    insert_thought(
                        session,
                        user_id=user_id,
                        kind="mission_builder",
                        content=f"mission ready: {response_text}",
                        source_interaction_id=None,
                    )
                    side_effects_applied.append("mission_executed")
            elif intent != "general_chat":
                delete_pending_clarification(session, user_id)
                pending_clarification = None
            else:
                context = _load_mission_context(mission_pending_before_turn)
                updated_context, next_question = _update_mission_context(context, message)
                if next_question is None:
                    delete_pending_clarification(session, user_id)
                    pending_clarification = None
                    response_text = _build_mission_ready_summary(updated_context)
                    insert_thought(
                        session,
                        user_id=user_id,
                        kind="mission_builder",
                        content=f"mission ready: {response_text}",
                        source_interaction_id=None,
                    )
                    side_effects_applied.append("mission_executed")
                else:
                    upsert_pending_clarification(
                        session,
                        user_id=user_id,
                        conversation_id=conversation_id,
                        original_message=str(context.get("original_message") or mission_pending_before_turn.original_message),
                        question=next_question,
                        missing_field=str((updated_context.get("missing_fields") or [mission_pending_before_turn.missing_field])[0]),
                        clarification_kind="mission",
                        clarification_context=json.dumps(updated_context),
                    )
                    response_text = next_question
                    decision = "CLARIFY"
                    projection_source_message = mission_pending_before_turn.original_message
                    pending_clarification = get_active_pending_clarification(
                        session,
                        user_id,
                        ttl=PENDING_CLARIFICATION_TTL,
                    )
        if (
            pending_clarification is not None
            and pending_clarification.clarification_kind != "mission"
            and intent != "open_loop_create"
        ):
            if pending_clarification.missing_field == "preferred_name":
                preferred_name = extract_preferred_name(message)
                if preferred_name is not None:
                    insert_fact(session, user_id=user_id, subject="user", predicate="preferred_name", value=preferred_name)
                    insert_thought(
                        session,
                        user_id=user_id,
                        kind="memory_write",
                        content=f"wrote fact: preferred_name={preferred_name}",
                        source_interaction_id=None,
                    )
                    delete_pending_clarification(session, user_id)
                    response_text = f"נעים להכיר, {preferred_name}."
                    side_effects_applied.append("fact_written")
                else:
                    delete_pending_clarification(session, user_id)
                    pending_clarification = None
            elif intent == "general_chat" and looks_like_time_answer(message):
                original_message = pending_clarification.original_message
                loop = build_open_loop_record(
                    user_id=user_id,
                    title=normalize_open_loop_title(original_message),
                    loop_type="reminder",
                    due_at=message,
                )
                loop_row = insert_open_loop(
                    session,
                    user_id=user_id,
                    title=str(loop["title"]),
                    loop_type=str(loop["loop_type"]),
                    status=str(loop["status"]),
                    horizon=str(loop["horizon"]),
                    due_at=loop["due_at"],
                )
                insert_open_loop_event(session, loop_row.id, "created", details="Resolved from clarification")
                insert_thought(
                    session,
                    user_id=user_id,
                    kind="open_loop",
                    content=f"created loop from clarification: {loop['title']}",
                    source_interaction_id=None,
                )
                delete_pending_clarification(session, user_id)
                intent = "open_loop_create"
                decision = "EXECUTE"
                response_text = "Open loop created."
                projection_source_message = original_message
                side_effects_applied.append("open_loop_created")
                created_from_pending_clarification = True
            elif intent == "general_chat" and is_invalid_clarification_answer(message):
                intent = "open_loop_create"
                decision = "CLARIFY"
                response_text = "Give me a specific time."
                projection_source_message = pending_clarification.original_message
            else:
                delete_pending_clarification(session, user_id)
                pending_clarification = None

        if intent == "memory_write":
            preference_fact = extract_preference_fact(message)
            if preference_fact is not None:
                _, value = preference_fact
                predicate = "likes_drink" if value.lower() in DRINK_VALUES else "likes"
            else:
                predicate = "likes_drink" if "coffee" in message.lower() or "drink" in message.lower() else "preference"
                value = message.split("I like ", 1)[1] if message.lower().startswith("i like ") else message
            insert_fact(session, user_id=user_id, subject="user", predicate=predicate, value=value)
            evidence = f"wrote fact: {predicate}={value[:30]}..." if len(value) > 30 else f"wrote fact: {predicate}={value}"
            insert_thought(session, user_id=user_id, kind="memory_write", content=evidence, source_interaction_id=None)
            logger.info("memory_write: predicate=%s value=%s", predicate, value)
            side_effects_applied.append("fact_written")
        elif intent == "memory_query":
            answer = resolve_fact_answer_from_db(session, user_id, message)
            response_text = answer or "No stored answer yet."
            logger.info("memory_query: found=%s", answer is not None)
        elif intent == "general_chat":
            preferred_name = find_preferred_name(session, user_id)
            if is_greeting(message):
                if preferred_name:
                    response_text = build_personalized_greeting(preferred_name)
                else:
                    response_text = build_address_question()
                    upsert_pending_clarification(
                        session,
                        user_id=user_id,
                        conversation_id=conversation_id,
                        original_message=message,
                        question=response_text,
                        missing_field="preferred_name",
                    )
        elif intent == "open_loop_create" and decision == "EXECUTE" and not created_from_pending_clarification:
            loop = build_open_loop_record(
                user_id=user_id,
                title=normalize_open_loop_title(message),
                loop_type="decision" if "decide" in message.lower() else "reminder",
                due_at=message,
            )
            loop_row = insert_open_loop(
                session,
                user_id=user_id,
                title=str(loop["title"]),
                loop_type=str(loop["loop_type"]),
                status=str(loop["status"]),
                horizon=str(loop["horizon"]),
                due_at=loop["due_at"],
            )
            insert_open_loop_event(session, loop_row.id, "created")
            evidence = f"created loop: {loop['title'][:30]}..." if len(loop['title']) > 30 else f"created loop: {loop['title']}"
            insert_thought(session, user_id=user_id, kind="open_loop", content=evidence, source_interaction_id=None)
            response_text = "Open loop created."
            logger.info("open_loop_create: type=%s title=%s", str(loop.get('loop_type')), message[:60])
            side_effects_applied.append("open_loop_created")
            delete_pending_clarification(session, user_id)
        elif intent == "open_loop_update" and decision == "EXECUTE":
            search_term = extract_update_search_term(message)
            due_at = extract_update_due_at(message)
            updated_loop = update_open_loop_due(session, user_id, search_term, due_at)
            if updated_loop:
                insert_open_loop_event(session, updated_loop.id, "updated", details=f"Updated due_at to {due_at}")
                insert_thought(
                    session,
                    user_id=user_id,
                    kind="open_loop_update",
                    content=f"updated loop_id: {updated_loop.id} due_at={due_at}",
                    source_interaction_id=None,
                )
                response_text = "Done."
                side_effects_applied.append("open_loop_updated")
            else:
                response_text = "Couldn't find a matching open loop to update."
        elif intent == "open_loop_create" and decision == "CLARIFY":
            upsert_pending_clarification(
                session,
                user_id=user_id,
                conversation_id=conversation_id,
                original_message=message,
                question=response_text,
                missing_field="time",
            )
        elif intent == "open_loop_close" and decision == "EXECUTE":
            search_term = message.lower().replace("mark done", "").replace("i finished", "").replace("i'm done with", "").replace("done with", "").replace("סיימתי את", "").replace("סיימתי", "").replace("חזרתי ל", "").replace("חזרתי", "").replace("בוצע", "").strip()
            search_term = extract_close_search_term(message)
            resolved_loop = mark_open_loop_resolved(session, user_id, search_term)
            if resolved_loop:
                insert_open_loop_event(session, resolved_loop.id, "resolved", details=f"Matched term: {search_term[:30]}")
                evidence = f"closed loop_id: {resolved_loop.id}"
                insert_thought(session, user_id=user_id, kind="open_loop_close", content=evidence, source_interaction_id=None)
                response_text = f"Marked as done: {resolved_loop.title}"
                logger.info("open_loop_close: resolved loop_id=%s", resolved_loop.id)
                side_effects_applied.append("open_loop_resolved")
            else:
                response_text = "Couldn't find a matching open loop to close."
                logger.warning("open_loop_close: not found for user=%s term=%s", user_id, search_term)
        elif intent == "open_loop_query":
            open_loops = list_open_loops(session, user_id)
            response_text = (
                "Open: " + "; ".join(loop.title for loop in open_loops) if open_loops else "No open loops."
            )
            logger.info("open_loop_query: count=%d", len(open_loops))
        elif intent == "date_query":
            from datetime import datetime
            response_text = datetime.now().strftime("%Y-%m-%d")
            logger.info("system_query: date")
        elif intent == "time_query":
            from datetime import datetime
            response_text = datetime.now().strftime("%H:%M")
            logger.info("system_query: time")
        elif intent == "weekday_query":
            from datetime import datetime
            response_text = datetime.now().strftime("%A")
            logger.info("system_query: weekday")
        elif intent == "weather_query":
            response_text = "25°C, sunny."
            logger.info("system_query: weather")
        elif intent == "help_query":
            response_text = "I can remember facts, manage tasks (open loops), and answer basic questions."
            logger.info("system_query: help")

        interaction = insert_interaction(
            session,
            user_id=user_id,
            channel=channel,
            message=message,
            intent=intent,
            decision=decision,
            response=response_text,
            external_update_id=external_update_id,
            external_message_id=external_message_id,
            external_chat_id=external_chat_id,
            external_user_id=external_user_id,
            idempotency_key=idempotency_key,
            direction="inbound",
            raw_update_json=raw_update_json,
        )
    except Exception:
        session.rollback()
        logger.error("process_message failed: user=%s channel=%s", user_id, channel, exc_info=True)
        raise
    finally:
        session.close()

    return RuntimeResult(
        intent=intent,
        decision=decision,
        response=response_text,
        interaction_id=interaction.id,
        side_effects_applied=side_effects_applied,
        idempotency_key=idempotency_key,
        replayed=False,
        projection_source_message=projection_source_message,
        outcome=build_runtime_outcome(
            intent=intent,
            decision=decision,
            response_text=response_text,
            source_message=projection_source_message,
        ),
    )

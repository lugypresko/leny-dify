import logging
from dataclasses import dataclass

from app.db import (
    build_open_loop_record,
    create_all,
    create_session,
    find_interaction_by_idempotency_key,
    has_processed_telegram_update,
    insert_fact,
    insert_interaction,
    insert_open_loop,
    insert_open_loop_event,
    insert_thought,
    list_open_loops,
    mark_open_loop_resolved,
)
from app.decisions import decide
from app.facts import extract_preference_fact, resolve_fact_answer_from_db
from app.intents import classify_intent

logger = logging.getLogger("lenny.runtime")

DRINK_VALUES = {"coffee", "tea", "water", "juice", "קפה", "תה", "מים", "מיץ"}


@dataclass
class RuntimeResult:
    intent: str
    decision: str
    response: str
    interaction_id: int | None = None
    side_effects_applied: list[str] | None = None
    idempotency_key: str | None = None
    replayed: bool = False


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
        if lowered.startswith("remind me to "):
            subject = message[len("Remind me to ") :]
            return f"When should I remind you to {subject}?"
        if message.startswith("תזכיר לי "):
            subject = message[len("תזכיר לי ") :]
            return f"מתי להזכיר לך {subject}?"
        return "When should I remind you?"
    return "Can you clarify what you mean?"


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
            return RuntimeResult(
                intent=replayed_interaction.intent,
                decision=replayed_interaction.decision,
                response=replayed_interaction.response,
                interaction_id=replayed_interaction.id,
                side_effects_applied=[],
                idempotency_key=idempotency_key,
                replayed=True,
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
            )

        side_effects_applied: list[str] = []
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
        elif intent == "open_loop_create" and decision == "EXECUTE":
            loop = build_open_loop_record(
                user_id=user_id,
                title=message,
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
        elif intent == "open_loop_close" and decision == "EXECUTE":
            search_term = message.lower().replace("mark done", "").replace("i finished", "").replace("i'm done with", "").replace("done with", "").replace("סיימתי את", "").replace("סיימתי", "").replace("חזרתי ל", "").replace("חזרתי", "").replace("בוצע", "").strip()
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
    )

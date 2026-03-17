import logging
import time

from fastapi import FastAPI, Request, Header, HTTPException
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.adapters.open_loop_store import DbOpenLoopStoreAdapter
from app.contracts.ui_response import UIResponse
from app.db import (
    create_all,
    create_session,
    has_processed_telegram_update,
    insert_interaction,
    insert_tool_execution_log,
    list_open_loops,
    get_stats,
)
from app.logging_config import get_trace_id, new_trace_id, setup_logging
from app.projection.ui_projection import project_runtime_outcome_to_ui_response
from app.schemas import (
    DailyDigestRequest,
    DailyDigestResponse,
    IngestClarification,
    IngestIdempotency,
    IngestMessageRequest,
    IngestMessageResponse,
    IngestResult,
    StatsResponse,
)
from app.runtime import process_message
from app.settings import get_settings
from app.telegram import extract_telegram_message, send_telegram_message
from app.ui import router as ui_router
from app.validation import BadRequestError, validate_ingest_request

setup_logging()
logger = logging.getLogger("lenny.api")

app = FastAPI(title="Lenny COS MVP")
app.mount("/ui-static", StaticFiles(directory="app/static/ui"), name="ui-static")
app.include_router(ui_router)


# ---------------------------------------------------------------------------
# Middleware: assign trace_id + log every request
# ---------------------------------------------------------------------------
@app.middleware("http")
async def trace_id_middleware(request: Request, call_next):
    tid = new_trace_id()
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000, 1)
    logger.info(
        "%s %s → %s (%.1fms)",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
        extra={
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": duration_ms,
        },
    )
    response.headers["X-Trace-Id"] = tid
    return response


@app.exception_handler(Exception)
def unhandled_error(_: Request, exc: Exception) -> JSONResponse:
    logger.error("unhandled error: %s", exc, exc_info=exc)
    return JSONResponse(status_code=500, content={"error": "internal_error", "detail": str(exc)})


@app.exception_handler(BadRequestError)
def bad_request_error(_: Request, exc: BadRequestError) -> JSONResponse:
    logger.warning("bad request: %s", exc)
    return JSONResponse(status_code=400, content={"error": "bad_request", "detail": str(exc)})


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/admin/stats", response_model=StatsResponse)
def get_admin_stats(x_admin_token: str | None = Header(default=None)) -> StatsResponse:
    settings = get_settings()
    if not settings.admin_secret:
        raise HTTPException(status_code=403, detail="Admin stats disabled in this environment (no secret config)")
    if x_admin_token != settings.admin_secret:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    create_all(settings.database_url)
    session = create_session(settings.database_url)
    try:
        stats = get_stats(session)
        logger.info("admin_stats: %s", stats)
        return StatsResponse(**stats)
    finally:
        session.close()


@app.post("/ingest-message", response_model=IngestMessageResponse)
def ingest_message(payload: IngestMessageRequest) -> IngestMessageResponse:
    settings = get_settings()
    validate_ingest_request(payload)

    logger.info(
        "ingest: channel=%s user=%s msg_len=%d",
        payload.channel,
        payload.user_id,
        len(payload.message),
        extra={"channel": payload.channel, "user_id": payload.user_id},
    )

    start = time.perf_counter()
    result = process_message(
        database_url=settings.database_url,
        user_id=payload.user_id,
        channel=payload.channel,
        message=payload.message,
        external_update_id=payload.external_update_id,
        external_message_id=payload.external_message_id,
        external_chat_id=payload.external_chat_id,
        external_user_id=payload.external_user_id,
        conversation_id=payload.conversation_id,
        idempotency_key=payload.idempotency_key,
    )
    duration_ms = round((time.perf_counter() - start) * 1000, 1)

    logger.info(
        "result: intent=%s decision=%s interaction_id=%s (%.1fms)",
        result.intent,
        result.decision,
        result.interaction_id,
        duration_ms,
        extra={
            "intent": result.intent,
            "decision": result.decision,
            "interaction_id": result.interaction_id,
            "duration_ms": duration_ms,
        },
    )

    return IngestMessageResponse(
        verdict=result.decision,
        intent=result.intent,
        result=IngestResult(response=result.response),
        clarification=IngestClarification(
            required=result.decision == "CLARIFY",
            question=result.response if result.decision == "CLARIFY" else None,
            clarification_id=f"{payload.user_id}:{payload.conversation_id or 'default'}:clarify"
            if result.decision == "CLARIFY"
            else None,
        ),
        side_effects_applied=result.side_effects_applied or [],
        idempotency=IngestIdempotency(
            key=result.idempotency_key,
            replayed=result.replayed,
        ),
    )


@app.post("/ui/message", response_model=UIResponse)
def ui_message(payload: IngestMessageRequest) -> UIResponse:
    settings = get_settings()
    validate_ingest_request(payload)

    result = process_message(
        database_url=settings.database_url,
        user_id=payload.user_id,
        channel=payload.channel,
        message=payload.message,
        external_update_id=payload.external_update_id,
        external_message_id=payload.external_message_id,
        external_chat_id=payload.external_chat_id,
        external_user_id=payload.external_user_id,
        conversation_id=payload.conversation_id,
        idempotency_key=payload.idempotency_key,
    )

    return project_runtime_outcome_to_ui_response(
        runtime_outcome=result.outcome,
        user_id=payload.user_id,
        trace_id=get_trace_id(),
        replayed=result.replayed,
        open_loop_store=DbOpenLoopStoreAdapter(settings.database_url),
    )


@app.post("/daily-digest", response_model=DailyDigestResponse)
def daily_digest(payload: DailyDigestRequest) -> DailyDigestResponse:
    settings = get_settings()
    create_all(settings.database_url)
    session = create_session(settings.database_url)

    try:
        open_loops = list_open_loops(session, payload.user_id)
        if not open_loops:
            logger.info("digest: user=%s loops=0", payload.user_id, extra={"user_id": payload.user_id})
            return DailyDigestResponse(response="No open loops for today.")

        now_loops = [loop for loop in open_loops if loop.horizon == "now"]
        selected = now_loops or open_loops
        summary = "; ".join(loop.title for loop in selected[:5])
        logger.info(
            "digest: user=%s loops=%d selected=%d",
            payload.user_id,
            len(open_loops),
            len(selected),
            extra={"user_id": payload.user_id},
        )
        return DailyDigestResponse(response=f"Today: {summary}")
    finally:
        session.close()


@app.post("/telegram/webhook")
def telegram_webhook(update: dict, request: Request) -> dict[str, str]:
    settings = get_settings()

    if settings.telegram_secret_token:
        token = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
        if not token or token != settings.telegram_secret_token:
            logger.warning("telegram: unauthorized webhook attempt")
            raise HTTPException(status_code=401, detail="Unauthorized")

    mapped = extract_telegram_message(update)
    if mapped is None:
        logger.info("telegram: ignored non-text update")
        return {"status": "ignored"}

    logger.info(
        "telegram: update_id=%s chat=%s user=%s",
        mapped["external_update_id"],
        mapped["external_chat_id"],
        mapped["external_user_id"],
        extra={
            "external_update_id": mapped["external_update_id"],
            "channel": "telegram",
        },
    )

    create_all(settings.database_url)
    session = create_session(settings.database_url)
    try:
        if has_processed_telegram_update(
            session,
            mapped["external_update_id"],
            mapped["external_message_id"],
            mapped["external_chat_id"],
        ):
            logger.info("telegram: duplicate update_id=%s", mapped["external_update_id"])
            return {"status": "duplicate"}
    finally:
        session.close()

    result = process_message(
        database_url=settings.database_url,
        user_id=mapped["user_id"],
        channel=mapped["channel"],
        message=mapped["message"],
        external_update_id=mapped["external_update_id"],
        external_message_id=mapped["external_message_id"],
        external_chat_id=mapped["external_chat_id"],
        external_user_id=mapped["external_user_id"],
        raw_update_json=mapped["raw_update_json"] if settings.save_raw_payloads else None,
    )

    logger.info(
        "telegram result: intent=%s decision=%s",
        result.intent,
        result.decision,
        extra={"intent": result.intent, "decision": result.decision},
    )

    # -----------------------------------------------------------------------
    # FIX: Fire-and-forget Telegram reply.
    # Previously, a send failure caused a 500 → Telegram retried → dedupe
    # blocked the retry → user message silently lost.
    # Now we catch the error, log it, and still return 200 to Telegram.
    # We also write a record to the tool_execution_logs table.
    # -----------------------------------------------------------------------
    if settings.telegram_bot_token:
        error_msg = None
        status = "ok"
        send_ms = None
        try:
            start = time.perf_counter()
            send_telegram_message(
                settings.telegram_bot_token,
                mapped["external_chat_id"],
                result.response,
            )
            send_ms = round((time.perf_counter() - start) * 1000, 1)
            logger.info(
                "telegram send: OK (%.1fms)",
                send_ms,
                extra={"tool": "send_telegram_message", "tool_status": "ok", "duration_ms": send_ms},
            )
        except Exception as exc:
            status = "error"
            error_msg = str(exc)
            logger.error(
                "telegram send: FAILED chat=%s error=%s",
                mapped["external_chat_id"],
                exc,
                exc_info=exc,
                extra={"tool": "send_telegram_message", "tool_status": "error"},
            )
            # Do NOT re-raise — the inbound message has already been processed
            # and stored. Re-raising would cause Telegram to retry, which would
            # hit dedupe and silently eat the message.

        session = create_session(settings.database_url)
        try:
            insert_tool_execution_log(
                session,
                tool_name="send_telegram_message",
                tool_args=f"chat_id={mapped['external_chat_id']}",
                status=status,
                latency_ms=send_ms,
                error_message=error_msg,
                source_interaction_id=str(result.interaction_id) if result.interaction_id else None,
            )
        finally:
            session.close()

    session = create_session(settings.database_url)
    try:
        insert_interaction(
            session,
            user_id=mapped["user_id"],
            channel="telegram",
            message=result.response,
            intent=result.intent,
            decision=result.decision,
            response=result.response,
            external_message_id=None,
            external_chat_id=mapped["external_chat_id"],
            external_user_id=mapped["external_user_id"],
            direction="outbound",
            raw_update_json=None,
        )
    finally:
        session.close()

    return {"status": "ok"}

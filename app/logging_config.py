"""Structured logging configuration for Lenny COS MVP.

Provides:
- JSON-formatted log output for machine parsing
- Human-readable fallback for local dev
- Request-scoped trace_id via contextvars
- Helper to attach trace_id to every log record
"""

from __future__ import annotations

import json
import logging
import sys
import uuid
from contextvars import ContextVar
from datetime import datetime, timezone

trace_id_var: ContextVar[str] = ContextVar("trace_id", default="")


def get_trace_id() -> str:
    return trace_id_var.get()


def new_trace_id() -> str:
    tid = uuid.uuid4().hex[:12]
    trace_id_var.set(tid)
    return tid


class JSONFormatter(logging.Formatter):
    """Emit each log record as a single JSON line."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        tid = get_trace_id()
        if tid:
            payload["trace_id"] = tid
        if record.exc_info and record.exc_info[1]:
            payload["error"] = str(record.exc_info[1])
            payload["error_type"] = type(record.exc_info[1]).__name__
        # Merge any extra fields passed via `logging.info("msg", extra={...})`
        for key in ("intent", "decision", "channel", "user_id", "duration_ms",
                     "status_code", "method", "path", "tool", "tool_status",
                     "interaction_id", "external_update_id"):
            val = getattr(record, key, None)
            if val is not None:
                payload[key] = val
        return json.dumps(payload, ensure_ascii=False)


def setup_logging(*, level: int = logging.INFO, json_output: bool = True) -> None:
    """Configure root logger with structured output."""
    root = logging.getLogger()
    # Avoid duplicate handlers on reload
    if any(isinstance(h, logging.StreamHandler) and getattr(h, "_lenny_configured", False) for h in root.handlers):
        return

    handler = logging.StreamHandler(sys.stdout)
    handler._lenny_configured = True  # type: ignore[attr-defined]
    if json_output:
        handler.setFormatter(JSONFormatter())
    else:
        handler.setFormatter(logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s (%(trace_id)s) %(message)s",
            defaults={"trace_id": ""},
        ))
    root.addHandler(handler)
    root.setLevel(level)
    # Quiet noisy libraries
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)

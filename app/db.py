from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Literal, TypedDict

from sqlalchemy import DateTime, String, Text, UniqueConstraint, create_engine, func, inspect, or_, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

LoopType = Literal["task", "reminder", "followup", "decision", "waiting"]


class Base(DeclarativeBase):
    pass


class Fact(Base):
    __tablename__ = "facts"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(String(255), index=True)
    subject: Mapped[str] = mapped_column(String(255))
    predicate: Mapped[str] = mapped_column(String(255), index=True)
    value: Mapped[str] = mapped_column(Text())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class OpenLoop(Base):
    __tablename__ = "open_loops"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(String(255), index=True)
    title: Mapped[str] = mapped_column(Text())
    loop_type: Mapped[str] = mapped_column(String(50), index=True)
    status: Mapped[str] = mapped_column(String(50), index=True)
    horizon: Mapped[str] = mapped_column(String(50), index=True)
    due_at: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class OpenLoopEvent(Base):
    __tablename__ = "open_loop_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    open_loop_id: Mapped[int] = mapped_column(index=True)
    event_type: Mapped[str] = mapped_column(String(50), index=True)
    details: Mapped[str | None] = mapped_column(Text(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PendingClarification(Base):
    __tablename__ = "pending_clarifications"
    __table_args__ = (UniqueConstraint("user_id", name="uq_pending_clarifications_user_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(String(255), index=True)
    conversation_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    original_message: Mapped[str] = mapped_column(Text())
    question: Mapped[str] = mapped_column(Text())
    missing_field: Mapped[str] = mapped_column(String(50), default="time")
    clarification_kind: Mapped[str] = mapped_column(String(50), default="reminder")
    clarification_context: Mapped[str | None] = mapped_column(Text(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Thought(Base):
    __tablename__ = "thoughts"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(String(255), index=True)
    kind: Mapped[str] = mapped_column(String(50), index=True)
    content: Mapped[str] = mapped_column(Text())
    source_interaction_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ToolExecutionLog(Base):
    __tablename__ = "tool_execution_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    tool_name: Mapped[str] = mapped_column(String(100), index=True)
    tool_args: Mapped[str | None] = mapped_column(Text(), nullable=True)
    status: Mapped[str] = mapped_column(String(50), index=True)
    latency_ms: Mapped[float | None] = mapped_column(nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text(), nullable=True)
    source_interaction_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Interaction(Base):
    __tablename__ = "interactions"
    __table_args__ = (
        UniqueConstraint("external_update_id", name="uq_interactions_external_update_id"),
        UniqueConstraint("idempotency_key", name="uq_interactions_idempotency_key"),
        UniqueConstraint(
            "external_message_id",
            "external_chat_id",
            "direction",
            name="uq_interactions_message_chat_direction",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(String(255), index=True)
    channel: Mapped[str] = mapped_column(String(100))
    message: Mapped[str] = mapped_column(Text())
    intent: Mapped[str] = mapped_column(String(50))
    decision: Mapped[str] = mapped_column(String(50))
    response: Mapped[str] = mapped_column(Text())
    external_update_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    external_message_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    external_chat_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    external_user_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    direction: Mapped[str] = mapped_column(String(50), default="inbound")
    raw_update_json: Mapped[str | None] = mapped_column(Text(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class FactRecord(TypedDict):
    user_id: str
    subject: str
    predicate: str
    value: str


TABLE_NAMES = {"facts", "open_loops", "open_loop_events", "pending_clarifications", "thoughts", "interactions", "tool_execution_logs"}


def create_engine_for_url(database_url: str):
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_engine(database_url, future=True, connect_args=connect_args)


def create_all(database_url: str) -> None:
    engine = create_engine_for_url(database_url)
    if database_url.startswith("sqlite"):
        inspector = inspect(engine)
        if "interactions" in inspector.get_table_names():
            interaction_columns = {column["name"] for column in inspector.get_columns("interactions")}
            required_columns = {
                "external_update_id",
                "external_message_id",
                "external_chat_id",
                "external_user_id",
                "idempotency_key",
                "direction",
                "raw_update_json",
            }
            if not required_columns <= interaction_columns:
                Base.metadata.drop_all(engine)
        if "pending_clarifications" in inspector.get_table_names():
            pending_columns = {column["name"] for column in inspector.get_columns("pending_clarifications")}
            if "clarification_kind" not in pending_columns:
                with engine.begin() as connection:
                    connection.execute(
                        text("ALTER TABLE pending_clarifications ADD COLUMN clarification_kind VARCHAR(50) NOT NULL DEFAULT 'reminder'")
                    )
            if "clarification_context" not in pending_columns:
                with engine.begin() as connection:
                    connection.execute(
                        text("ALTER TABLE pending_clarifications ADD COLUMN clarification_context TEXT")
                    )
    Base.metadata.create_all(engine)


def create_session(database_url: str) -> Session:
    engine = create_engine_for_url(database_url)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)()


def build_fact_record(user_id: str, subject: str, predicate: str, value: str) -> FactRecord:
    return {"user_id": user_id, "subject": subject, "predicate": predicate, "value": value}


def build_open_loop_record(user_id: str, title: str, loop_type: LoopType, due_at: str | None) -> dict[str, str | None]:
    return {
        "user_id": user_id,
        "title": title,
        "loop_type": loop_type,
        "status": "open",
        "horizon": "now" if due_at else "next",
        "due_at": due_at,
    }


def build_thought_record(
    user_id: str, kind: str, content: str, source_interaction_id: str | None
) -> dict[str, str | None]:
    return {
        "user_id": user_id,
        "kind": kind,
        "content": content,
        "source_interaction_id": source_interaction_id,
    }


def build_interaction_record(
    user_id: str,
    channel: str,
    message: str,
    intent: str,
    decision: str,
    response: str = "",
    *,
    external_update_id: str | None = None,
    external_message_id: str | None = None,
    external_chat_id: str | None = None,
    external_user_id: str | None = None,
    idempotency_key: str | None = None,
    direction: str = "inbound",
    raw_update_json: str | None = None,
) -> dict[str, str]:
    return {
        "user_id": user_id,
        "channel": channel,
        "message": message,
        "intent": intent,
        "decision": decision,
        "response": response,
        "external_update_id": external_update_id or "",
        "external_message_id": external_message_id or "",
        "external_chat_id": external_chat_id or "",
        "external_user_id": external_user_id or "",
        "idempotency_key": idempotency_key or "",
        "direction": direction,
        "raw_update_json": raw_update_json or "",
    }


def insert_fact(session: Session, user_id: str, subject: str, predicate: str, value: str) -> Fact:
    row = Fact(user_id=user_id, subject=subject, predicate=predicate, value=value)
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


def insert_open_loop(
    session: Session, user_id: str, title: str, loop_type: str, status: str, horizon: str, due_at: str | None
) -> OpenLoop:
    row = OpenLoop(
        user_id=user_id,
        title=title,
        loop_type=loop_type,
        status=status,
        horizon=horizon,
        due_at=due_at,
    )
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


def insert_open_loop_event(session: Session, open_loop_id: int, event_type: str, details: str | None = None) -> OpenLoopEvent:
    row = OpenLoopEvent(open_loop_id=open_loop_id, event_type=event_type, details=details)
    session.add(row)
    session.commit()
    session.refresh(row)
    return row

def insert_thought(session: Session, user_id: str, kind: str, content: str, source_interaction_id: str | None) -> Thought:
    row = Thought(user_id=user_id, kind=kind, content=content, source_interaction_id=source_interaction_id)
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


def insert_interaction(
    session: Session,
    user_id: str,
    channel: str,
    message: str,
    intent: str,
    decision: str,
    response: str,
    *,
    external_update_id: str | None = None,
    external_message_id: str | None = None,
    external_chat_id: str | None = None,
    external_user_id: str | None = None,
    idempotency_key: str | None = None,
    direction: str = "inbound",
    raw_update_json: str | None = None,
) -> Interaction:
    row = Interaction(
        user_id=user_id,
        channel=channel,
        message=message,
        intent=intent,
        decision=decision,
        response=response,
        external_update_id=external_update_id,
        external_message_id=external_message_id,
        external_chat_id=external_chat_id,
        external_user_id=external_user_id,
        idempotency_key=idempotency_key,
        direction=direction,
        raw_update_json=raw_update_json,
    )
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


def insert_tool_execution_log(
    session: Session,
    tool_name: str,
    tool_args: str | None,
    status: str,
    latency_ms: float | None,
    error_message: str | None,
    source_interaction_id: str | None,
) -> ToolExecutionLog:
    row = ToolExecutionLog(
        tool_name=tool_name,
        tool_args=tool_args,
        status=status,
        latency_ms=latency_ms,
        error_message=error_message,
        source_interaction_id=source_interaction_id,
    )
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


def find_fact_answer(session: Session, user_id: str, predicate: str) -> str | None:
    stmt = (
        select(Fact.value)
        .where(Fact.user_id == user_id)
        .where(Fact.predicate == predicate)
        .order_by(Fact.id.desc())
        .limit(1)
    )
    return session.execute(stmt).scalar_one_or_none()


def list_open_loops(session: Session, user_id: str) -> list[OpenLoop]:
    stmt = (
        select(OpenLoop)
        .where(OpenLoop.user_id == user_id)
        .where(OpenLoop.status == "open")
        .order_by(OpenLoop.horizon.asc(), OpenLoop.id.asc())
    )
    return list(session.execute(stmt).scalars())


def get_pending_clarification(session: Session, user_id: str) -> PendingClarification | None:
    stmt = (
        select(PendingClarification)
        .where(PendingClarification.user_id == user_id)
        .order_by(PendingClarification.id.desc())
        .limit(1)
    )
    return session.execute(stmt).scalar_one_or_none()


def get_active_pending_clarification(
    session: Session,
    user_id: str,
    *,
    ttl: timedelta,
    now: datetime | None = None,
) -> PendingClarification | None:
    row = get_pending_clarification(session, user_id)
    if row is None:
        return None

    current_time = now or datetime.now(UTC)
    updated_at = row.updated_at
    if updated_at.tzinfo is not None and current_time.tzinfo is None:
        current_time = datetime.now(updated_at.tzinfo)
    if updated_at.tzinfo is None and current_time.tzinfo is not None:
        current_time = current_time.replace(tzinfo=None)

    if current_time - updated_at > ttl:
        session.delete(row)
        session.commit()
        return None

    return row


def upsert_pending_clarification(
    session: Session,
    *,
    user_id: str,
    conversation_id: str | None,
    original_message: str,
    question: str,
    missing_field: str = "time",
    clarification_kind: str = "reminder",
    clarification_context: str | None = None,
) -> PendingClarification:
    row = get_pending_clarification(session, user_id)
    if row is None:
        row = PendingClarification(
            user_id=user_id,
            conversation_id=conversation_id,
            original_message=original_message,
            question=question,
            missing_field=missing_field,
            clarification_kind=clarification_kind,
            clarification_context=clarification_context,
        )
        session.add(row)
    else:
        row.conversation_id = conversation_id
        row.original_message = original_message
        row.question = question
        row.missing_field = missing_field
        row.clarification_kind = clarification_kind
        row.clarification_context = clarification_context
    session.commit()
    session.refresh(row)
    return row


def delete_pending_clarification(session: Session, user_id: str) -> None:
    row = get_pending_clarification(session, user_id)
    if row is None:
        return
    session.delete(row)
    session.commit()

def mark_open_loop_resolved(session: Session, user_id: str, search_query: str) -> OpenLoop | None:
    # simple substring match to find a matching open loop
    stmt = (
        select(OpenLoop)
        .where(OpenLoop.user_id == user_id)
        .where(OpenLoop.status == "open")
        .where(OpenLoop.title.icontains(search_query))
        .order_by(OpenLoop.id.desc())
        .limit(1)
    )
    row = session.execute(stmt).scalar_one_or_none()
    if row is not None:
        row.status = "resolved"
        session.commit()
        session.refresh(row)
    return row


def update_open_loop_due(session: Session, user_id: str, search_query: str, due_at: str) -> OpenLoop | None:
    stmt = (
        select(OpenLoop)
        .where(OpenLoop.user_id == user_id)
        .where(OpenLoop.status == "open")
        .where(OpenLoop.title.icontains(search_query))
        .order_by(OpenLoop.id.desc())
        .limit(1)
    )
    row = session.execute(stmt).scalar_one_or_none()
    if row is not None:
        row.due_at = due_at
        row.horizon = "now"
        session.commit()
        session.refresh(row)
    return row

def get_stats(session: Session) -> dict[str, int]:
    from sqlalchemy import func
    return {
        "interactions": session.execute(select(func.count(Interaction.id))).scalar_one() or 0,
        "facts": session.execute(select(func.count(Fact.id))).scalar_one() or 0,
        "open_loops_open": session.execute(select(func.count(OpenLoop.id)).where(OpenLoop.status == "open")).scalar_one() or 0,
        "open_loops_resolved": session.execute(select(func.count(OpenLoop.id)).where(OpenLoop.status == "resolved")).scalar_one() or 0,
        "tool_executions": session.execute(select(func.count(ToolExecutionLog.id))).scalar_one() or 0,
    }


def has_processed_telegram_update(
    session: Session,
    external_update_id: str | None,
    external_message_id: str | None,
    external_chat_id: str | None,
) -> bool:
    conditions = []
    if external_update_id:
        conditions.append(Interaction.external_update_id == external_update_id)
    if external_message_id and external_chat_id:
        conditions.append(
            (Interaction.external_message_id == external_message_id)
            & (Interaction.external_chat_id == external_chat_id)
            & (Interaction.direction == "inbound")
        )

    if not conditions:
        return False

    stmt = select(Interaction.id).where(or_(*conditions)).limit(1)
    return session.execute(stmt).scalar_one_or_none() is not None


def find_interaction_by_idempotency_key(session: Session, idempotency_key: str | None) -> Interaction | None:
    if not idempotency_key:
        return None

    stmt = select(Interaction).where(Interaction.idempotency_key == idempotency_key).limit(1)
    return session.execute(stmt).scalar_one_or_none()

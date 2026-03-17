from __future__ import annotations

from typing import Protocol

from app.contracts.ui_response import OpenLoopSnapshotItem
from app.db import create_session, list_open_loops


class OpenLoopStoreAdapter(Protocol):
    def list_open_loop_snapshot_items(self, user_id: str) -> list[OpenLoopSnapshotItem]:
        raise NotImplementedError


def _open_loop_sort_key(row: object) -> tuple[int, str, int]:
    due_at = getattr(row, "due_at", None)
    if due_at:
        return (0, str(due_at), int(getattr(row, "id", 0)))
    return (1, "", int(getattr(row, "id", 0)))


class DbOpenLoopStoreAdapter:
    def __init__(self, database_url: str) -> None:
        self.database_url = database_url

    def list_open_loop_snapshot_items(self, user_id: str) -> list[OpenLoopSnapshotItem]:
        session = create_session(self.database_url)
        try:
            rows = list_open_loops(session, user_id)
            open_rows = [row for row in rows if getattr(row, "status", None) == "open"]
            ordered_rows = sorted(open_rows, key=_open_loop_sort_key)[:5]
            return [
                OpenLoopSnapshotItem(
                    id=str(row.id),
                    title=str(row.title),
                    dueLabel=str(row.due_at or ""),
                )
                for row in ordered_rows
            ]
        finally:
            session.close()

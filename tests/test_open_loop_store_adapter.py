from types import SimpleNamespace

from app.adapters.open_loop_store import DbOpenLoopStoreAdapter


def test_open_loop_store_adapter_filters_sorts_and_limits_snapshot(monkeypatch) -> None:
    fake_rows = [
        SimpleNamespace(id=7, title="No due yet", status="open", due_at=None),
        SimpleNamespace(id=2, title="Second due", status="open", due_at="2026-03-20T09:00:00Z"),
        SimpleNamespace(id=4, title="Resolved item", status="resolved", due_at="2026-03-19T09:00:00Z"),
        SimpleNamespace(id=1, title="First due", status="open", due_at="2026-03-18T09:00:00Z"),
        SimpleNamespace(id=3, title="Third due", status="open", due_at="2026-03-21T09:00:00Z"),
        SimpleNamespace(id=5, title="Fourth due", status="open", due_at="2026-03-22T09:00:00Z"),
        SimpleNamespace(id=6, title="Fifth due", status="open", due_at="2026-03-23T09:00:00Z"),
    ]

    class DummySession:
        def close(self) -> None:
            return None

    monkeypatch.setattr(
        "app.adapters.open_loop_store.create_session",
        lambda database_url: DummySession(),
    )
    monkeypatch.setattr(
        "app.adapters.open_loop_store.list_open_loops",
        lambda session, user_id: fake_rows,
    )

    adapter = DbOpenLoopStoreAdapter(database_url="sqlite:///test.db")

    snapshot = adapter.list_open_loop_snapshot_items("user-123")

    assert [item.title for item in snapshot] == [
        "First due",
        "Second due",
        "Third due",
        "Fourth due",
        "Fifth due",
    ]
    assert all(item.id for item in snapshot)
    assert all(isinstance(item.dueLabel, str) for item in snapshot)

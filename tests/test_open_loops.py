from app.open_loops import choose_horizon


def test_choose_horizon_returns_now_for_due_items() -> None:
    assert choose_horizon("2026-03-14T09:00:00Z") == "now"


def test_choose_horizon_returns_next_without_due_date() -> None:
    assert choose_horizon(None) == "next"

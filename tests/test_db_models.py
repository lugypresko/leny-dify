from app.db import OpenLoop, build_open_loop_record


def test_decision_is_an_open_loop_type() -> None:
    loop = build_open_loop_record(
        user_id="user-1",
        title="Choose CRM",
        loop_type="decision",
        due_at=None,
    )

    assert loop["loop_type"] == "decision"
    assert loop["status"] == "open"


def test_open_loop_model_exists() -> None:
    assert OpenLoop.__tablename__ == "open_loops"

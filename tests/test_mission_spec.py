from app.intents import is_mission_candidate
from app.mission_spec import build_mission_spec


def test_is_mission_candidate_for_marketing_strategy_request() -> None:
    assert is_mission_candidate("תכין לי אסטרטגיית שיווק") is True


def test_is_mission_candidate_handles_spacing_and_punctuation() -> None:
    assert is_mission_candidate("  תכין לי   אסטרטגיית שיווק !!!  ") is True


def test_is_mission_candidate_for_simple_greeting() -> None:
    assert is_mission_candidate("hello") is False


def test_is_mission_candidate_rejects_keyword_only_inputs() -> None:
    assert is_mission_candidate("marketing") is False
    assert is_mission_candidate("strategy") is False


def test_is_mission_candidate_rejects_small_chatty_mentions() -> None:
    assert is_mission_candidate("I love marketing") is False


def test_build_mission_spec_extracts_partial_marketing_strategy() -> None:
    spec = build_mission_spec("תכין לי אסטרטגיית שיווק")

    assert spec.task_type == "marketing_strategy"
    assert spec.goal is None
    assert spec.target_audience is None
    assert set(spec.missing_fields) == {"goal", "target_audience"}
    assert spec.is_ready is False


def test_build_mission_spec_marks_ready_when_goal_and_audience_exist() -> None:
    spec = build_mission_spec("תכין לי אסטרטגיית שיווק ללידים עבור CTOs SaaS 50-200")

    assert spec.task_type == "marketing_strategy"
    assert spec.goal == "leads"
    assert spec.target_audience == "CTOs SaaS 50-200"
    assert spec.missing_fields == []
    assert spec.is_ready is True

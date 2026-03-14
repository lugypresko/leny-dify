from app.db import Base


def test_alembic_targets_application_metadata() -> None:
    assert "facts" in Base.metadata.tables
    assert "open_loops" in Base.metadata.tables

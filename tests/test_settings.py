from pathlib import Path
from uuid import uuid4

from app.settings import Settings
from app.settings import get_settings


def test_settings_exposes_database_url() -> None:
    settings = Settings(database_url="sqlite:///./test.db")

    assert settings.database_url == "sqlite:///./test.db"


def test_get_settings_prefers_process_env_over_files(monkeypatch) -> None:
    project_dir = Path("test-artifacts") / f"settings-{uuid4().hex}"
    project_dir.mkdir()
    (project_dir / ".env").write_text("TELEGRAM_BOT_TOKEN=project-token\n", encoding="utf-8")
    (project_dir.parent / ".env").write_text("TELEGRAM_BOT_TOKEN=parent-token\n", encoding="utf-8")

    monkeypatch.chdir(project_dir)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "process-token")

    settings = get_settings()

    assert settings.telegram_bot_token == "process-token"

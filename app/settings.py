import os
from pathlib import Path

from pydantic import BaseModel


class Settings(BaseModel):
    database_url: str = "sqlite:///./lenny.db"
    telegram_bot_token: str | None = None
    telegram_secret_token: str | None = None
    admin_secret: str | None = None
    public_webhook_url: str | None = None
    save_raw_payloads: bool = False


def _load_env_file(env_path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not env_path.exists():
        return values

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")

    return values


def get_settings() -> Settings:
    project_env = _load_env_file(Path(".env"))
    parent_env = _load_env_file(Path("..") / ".env")

    def read_value(key: str, default: str | None = None) -> str | None:
        if key in os.environ:
            return os.environ[key]
        if key in project_env:
            return project_env[key]
        if key in parent_env:
            return parent_env[key]
        return default

    return Settings(
        database_url=read_value("LENNY_DATABASE_URL", "sqlite:///./lenny.db") or "sqlite:///./lenny.db",
        telegram_bot_token=read_value("TELEGRAM_BOT_TOKEN"),
        telegram_secret_token=read_value("TELEGRAM_SECRET_TOKEN"),
        admin_secret=read_value("ADMIN_SECRET"),
        public_webhook_url=read_value("PUBLIC_WEBHOOK_URL"),
        save_raw_payloads=read_value("SAVE_RAW_PAYLOADS", "false").lower() == "true",
    )

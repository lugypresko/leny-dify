from pathlib import Path

from app.main import app as main_app
from app.server import app as vercel_app
from api.index import app as api_app


def test_vercel_entrypoint_exports_main_app() -> None:
    assert vercel_app is main_app


def test_api_index_exports_main_app() -> None:
    assert api_app is main_app


def test_runtime_manifests_include_httpx_for_telegram_imports() -> None:
    requirements = Path("requirements.txt").read_text(encoding="utf-8")
    pyproject = Path("pyproject.toml").read_text(encoding="utf-8")

    assert "httpx" in requirements
    assert '"httpx"' in pyproject

from app.main import app as main_app
from app.server import app as vercel_app
from api.index import app as api_app


def test_vercel_entrypoint_exports_main_app() -> None:
    assert vercel_app is main_app


def test_api_index_exports_main_app() -> None:
    assert api_app is main_app

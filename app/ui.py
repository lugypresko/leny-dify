from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse


router = APIRouter()
UI_DIR = Path(__file__).parent / "static" / "ui"


@router.get("/ui")
def ui_shell() -> FileResponse:
    return FileResponse(UI_DIR / "index.html")

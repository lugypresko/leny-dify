from pathlib import Path
from uuid import uuid4

import pytest


@pytest.fixture
def db_file_path() -> Path:
    base_dir = Path("test-artifacts")
    base_dir.mkdir(exist_ok=True)
    return base_dir / f"{uuid4().hex}.db"

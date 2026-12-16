import os
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets" / "test"
MODELS = ROOT / "models"


@pytest.fixture
def tmp(tmp_path: Path) -> Path:
    return tmp_path


def need(path: Path):
    return pytest.mark.skipif(not path.exists(), reason=f"recurso ausente: {path} (rode scripts/install.sh)")


os.environ.setdefault("JARVIS_DATA_DIR", tempfile.mkdtemp(prefix="jarvis-test-"))

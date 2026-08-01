"""pytest 共享 fixtures — 用临时 sqlite 库 + TestClient."""
from __future__ import annotations

import os
import sys
from pathlib import Path

# 把项目根加入 sys.path，确保能导入 backend.app / learning_ext
ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pytest
from fastapi.testclient import TestClient

from backend.app import app


@pytest.fixture()
def client():
    """返回 FastAPI TestClient（共享 app，用项目统一 sqlite 库）."""
    with TestClient(app) as c:
        yield c

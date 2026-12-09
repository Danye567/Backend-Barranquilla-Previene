import os
import sys
from pathlib import Path

import pytest
from sqlalchemy.exc import SQLAlchemyError


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))
os.environ["JWT_SECRET"] = "pytest-only-signing-key-that-is-at-least-32-bytes"


@pytest.fixture(scope="module")
def api_client():
    from fastapi.testclient import TestClient

    from app.database.connection import engine
    from app.main import app

    try:
        with engine.connect() as connection:
            connection.exec_driver_sql("SELECT 1")
    except SQLAlchemyError as exc:
        pytest.skip(f"MariaDB de integración no disponible: {type(exc).__name__}")

    with TestClient(app) as client:
        yield client

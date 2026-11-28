"""Fixtures pytest : base isolée par exécution, client API, démarrage simulé."""

import os
import sys
import tempfile
from pathlib import Path

import pytest

_BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_BACKEND_DIR))

_TMPDIR = tempfile.mkdtemp(prefix="srhm_test_")
os.environ["SRHM_DATABASE_URL"] = f"sqlite:///{Path(_TMPDIR) / 'test.db'}"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.database import SessionLocal, engine  # noqa: E402
from app.models import Person  # noqa: E402
from app.seed import seed_all  # noqa: E402
from app.services import tick  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def seeded_database():
    Base_create = __import__("app.database", fromlist=["Base"]).Base
    Base_create.metadata.create_all(bind=engine)
    db = SessionLocal()
    seed_all(db, total=120)
    db.close()
    yield


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def advance_days(days: int):
    db = SessionLocal()
    try:
        result = tick(db, days)
        return result
    finally:
        db.close()

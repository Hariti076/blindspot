import os
import tempfile
from pathlib import Path

fd, path = tempfile.mkstemp(suffix=".db")
os.close(fd)
os.environ["DATABASE_URL"] = "sqlite:///" + Path(path).as_posix()
os.environ["JWT_SECRET"] = "test-secret"
os.environ["COOKIE_SECURE"] = "false"
os.environ["GOOGLE_CLIENT_ID"] = ""

import pytest
from fastapi.testclient import TestClient

from app.db import SessionLocal, init_db
from app.limiter import limiter
from app.main import app
from app.models import Audit, RefreshToken, User

init_db()


@pytest.fixture(autouse=True)
def clean():
    limiter.reset()
    db = SessionLocal()
    db.query(Audit).delete()
    db.query(RefreshToken).delete()
    db.query(User).delete()
    db.commit()
    db.close()
    yield


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def csrf(client: TestClient) -> str:
    response = client.get("/api/auth/csrf")
    assert response.status_code == 200
    return response.json()["csrf_token"]


def post(client: TestClient, url: str, payload: dict):
    token = csrf(client)
    return client.post(url, json=payload, headers={"X-CSRF-Token": token})

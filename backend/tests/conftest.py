from __future__ import annotations

import os
import tempfile
from collections.abc import Iterator

import pytest

os.environ.setdefault("SLA_WORKER_ENABLED", "false")

_TMP_DIR = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP_DIR}/test.db"
os.environ["STORAGE_DIR"] = tempfile.mkdtemp()

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _database() -> Iterator[None]:
    Base.metadata.create_all(bind=engine)
    seed()
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db() -> Iterator[object]:
    with SessionLocal() as session:
        yield session


@pytest.fixture(scope="session")
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


def _token(client: TestClient, identifier: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"identifier": identifier, "password": "Password@123"},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


@pytest.fixture()
def citizen_headers(client: TestClient) -> dict[str, str]:
    return {"Authorization": f"Bearer {_token(client, '9333333333')}"}


@pytest.fixture()
def officer_headers(client: TestClient) -> dict[str, str]:
    """Water department officer."""
    return {"Authorization": f"Bearer {_token(client, '9000000001')}"}


@pytest.fixture()
def road_officer_headers(client: TestClient) -> dict[str, str]:
    """Public works (roads) officer."""
    return {"Authorization": f"Bearer {_token(client, '9000000004')}"}


@pytest.fixture()
def admin_headers(client: TestClient) -> dict[str, str]:
    return {"Authorization": f"Bearer {_token(client, '9222222222')}"}

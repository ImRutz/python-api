"""Shared pytest fixtures: an isolated app instance backed by a temporary SQLite file."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.main import create_app  # noqa: E402

TEST_TOKEN = "test-token"


@pytest.fixture()
def app(tmp_path):
    return create_app(database_path=str(tmp_path / "test.db"), api_token=TEST_TOKEN)


@pytest.fixture()
def client(app):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def auth():
    return {"Authorization": f"Bearer {TEST_TOKEN}"}


def make_task(client, auth, **overrides):
    payload = {"title": "Write tests", "description": "Cover the API", **overrides}
    response = client.post("/api/tasks", json=payload, headers=auth)
    assert response.status_code == 201, response.text
    return response.json()

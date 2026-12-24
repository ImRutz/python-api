"""Bearer-token authentication on /api/tasks."""

from __future__ import annotations


def test_missing_token_is_rejected(client):
    response = client.get("/api/tasks")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.json()["detail"] == "Missing bearer token"


def test_wrong_token_is_rejected(client):
    response = client.get("/api/tasks", headers={"Authorization": "Bearer nope"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid bearer token"


def test_wrong_scheme_is_rejected(client, auth):
    response = client.get("/api/tasks", headers={"Authorization": "Basic abc"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Missing bearer token"


def test_valid_token_is_accepted(client, auth):
    response = client.get("/api/tasks", headers=auth)
    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "limit": 20, "offset": 0}


def test_mutations_require_token(client):
    response = client.post("/api/tasks", json={"title": "No auth"})
    assert response.status_code == 401
    stats = client.get("/api/tasks/stats")
    assert stats.status_code == 401

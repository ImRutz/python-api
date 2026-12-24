"""CRUD, validation, filtering and statistics for /api/tasks."""

from __future__ import annotations

from datetime import date, timedelta

from conftest import make_task


def test_create_task_returns_defaults(client, auth):
    response = client.post("/api/tasks", json={"title": "  Ship the API  "}, headers=auth)
    assert response.status_code == 201
    task = response.json()
    assert task["id"] == 1
    assert task["title"] == "Ship the API"
    assert task["description"] == ""
    assert task["status"] == "todo"
    assert task["priority"] == "medium"
    assert task["due_date"] is None
    assert task["created_at"] == task["updated_at"]
    assert task["created_at"].endswith(("+00:00", "Z"))


def test_create_task_with_all_fields(client, auth):
    task = make_task(
        client,
        auth,
        title="Write docs",
        description="README + endpoint table",
        status="doing",
        priority="high",
        due_date="2030-01-15",
    )
    assert task["status"] == "doing"
    assert task["priority"] == "high"
    assert task["due_date"] == "2030-01-15"


def test_create_task_validation(client, auth):
    cases = [
        {},
        {"title": ""},
        {"title": "   "},
        {"title": "x" * 121},
        {"title": "ok", "status": "blocked"},
        {"title": "ok", "priority": "urgent"},
        {"title": "ok", "due_date": "15-01-2030"},
        {"title": "ok", "description": "x" * 2001},
    ]
    for payload in cases:
        response = client.post("/api/tasks", json=payload, headers=auth)
        assert response.status_code == 422, payload


def test_get_task_and_not_found(client, auth):
    task = make_task(client, auth, title="Find me")
    found = client.get(f"/api/tasks/{task['id']}", headers=auth)
    assert found.status_code == 200
    assert found.json() == task

    missing = client.get("/api/tasks/999", headers=auth)
    assert missing.status_code == 404
    assert missing.json()["detail"] == "Task 999 not found"

    assert client.get("/api/tasks/0", headers=auth).status_code == 422


def test_put_replaces_task(client, auth):
    task = make_task(
        client, auth, title="Old", description="old", status="todo", priority="low", due_date="2030-01-01"
    )
    response = client.put(
        f"/api/tasks/{task['id']}",
        json={"title": "New", "status": "done", "priority": "high"},
        headers=auth,
    )
    assert response.status_code == 200
    updated = response.json()
    assert updated["id"] == task["id"]
    assert updated["title"] == "New"
    assert updated["description"] == ""
    assert updated["status"] == "done"
    assert updated["priority"] == "high"
    assert updated["due_date"] is None
    assert updated["created_at"] == task["created_at"]
    assert updated["updated_at"] >= task["updated_at"]


def test_patch_only_changes_provided_fields(client, auth):
    task = make_task(client, auth, title="Patch me", description="keep", priority="low")
    response = client.patch(f"/api/tasks/{task['id']}", json={"status": "doing"}, headers=auth)
    assert response.status_code == 200
    updated = response.json()
    assert updated["title"] == "Patch me"
    assert updated["description"] == "keep"
    assert updated["priority"] == "low"
    assert updated["status"] == "doing"


def test_patch_can_clear_due_date_and_rejects_blank_title(client, auth):
    task = make_task(client, auth, title="Due soon", due_date="2030-05-01")
    cleared = client.patch(f"/api/tasks/{task['id']}", json={"due_date": None}, headers=auth)
    assert cleared.status_code == 200
    assert cleared.json()["due_date"] is None

    blank = client.patch(f"/api/tasks/{task['id']}", json={"title": "  "}, headers=auth)
    assert blank.status_code == 422
    null_title = client.patch(f"/api/tasks/{task['id']}", json={"title": None}, headers=auth)
    assert null_title.status_code == 422


def test_patch_empty_body_and_missing_task(client, auth):
    task = make_task(client, auth, title="No-op")
    same = client.patch(f"/api/tasks/{task['id']}", json={}, headers=auth)
    assert same.status_code == 200
    assert same.json() == task

    missing = client.patch("/api/tasks/404", json={"status": "done"}, headers=auth)
    assert missing.status_code == 404
    missing_put = client.put("/api/tasks/404", json={"title": "Ghost"}, headers=auth)
    assert missing_put.status_code == 404


def test_delete_task(client, auth):
    task = make_task(client, auth, title="Delete me")
    response = client.delete(f"/api/tasks/{task['id']}", headers=auth)
    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"/api/tasks/{task['id']}", headers=auth).status_code == 404
    assert client.delete(f"/api/tasks/{task['id']}", headers=auth).status_code == 404


def test_list_ordering_and_pagination(client, auth):
    for i in range(5):
        make_task(client, auth, title=f"Task {i}")

    first_page = client.get("/api/tasks?limit=2", headers=auth).json()
    assert first_page["total"] == 5
    assert first_page["limit"] == 2
    assert first_page["offset"] == 0
    assert [t["title"] for t in first_page["items"]] == ["Task 4", "Task 3"]

    second_page = client.get("/api/tasks?limit=2&offset=2", headers=auth).json()
    assert [t["title"] for t in second_page["items"]] == ["Task 2", "Task 1"]

    beyond = client.get("/api/tasks?offset=50", headers=auth).json()
    assert beyond["items"] == []
    assert beyond["total"] == 5


def test_list_validation(client, auth):
    for query in ("limit=0", "limit=101", "offset=-1", "status=nope", "priority=urgent"):
        assert client.get(f"/api/tasks?{query}", headers=auth).status_code == 422, query


def test_list_filters_and_search(client, auth):
    make_task(client, auth, title="Fix login bug", description="auth flow", status="todo", priority="high")
    make_task(client, auth, title="Write README", description="documentation", status="done", priority="low")
    make_task(client, auth, title="100% coverage", description="tests", status="doing", priority="high")

    by_status = client.get("/api/tasks?status=done", headers=auth).json()
    assert [t["title"] for t in by_status["items"]] == ["Write README"]

    by_priority = client.get("/api/tasks?priority=high", headers=auth).json()
    assert by_priority["total"] == 2

    combined = client.get("/api/tasks?priority=high&status=todo", headers=auth).json()
    assert [t["title"] for t in combined["items"]] == ["Fix login bug"]

    search = client.get("/api/tasks?q=readme", headers=auth).json()
    assert [t["title"] for t in search["items"]] == ["Write README"]

    search_desc = client.get("/api/tasks?q=auth", headers=auth).json()
    assert [t["title"] for t in search_desc["items"]] == ["Fix login bug"]

    literal_percent = client.get("/api/tasks?q=%25", headers=auth).json()
    assert [t["title"] for t in literal_percent["items"]] == ["100% coverage"]

    literal_underscore = client.get("/api/tasks?q=_", headers=auth).json()
    assert literal_underscore["items"] == []


def test_stats_counts_and_overdue(client, auth):
    today = date.today()
    make_task(client, auth, title="Overdue todo", status="todo", priority="high", due_date=(today - timedelta(days=2)).isoformat())
    make_task(client, auth, title="Due today", status="doing", priority="medium", due_date=today.isoformat())
    make_task(client, auth, title="Done late", status="done", priority="low", due_date=(today - timedelta(days=5)).isoformat())
    make_task(client, auth, title="No due date", status="todo", priority="high")

    stats = client.get("/api/tasks/stats", headers=auth)
    assert stats.status_code == 200
    assert stats.json() == {
        "total": 4,
        "by_status": {"todo": 2, "doing": 1, "done": 1},
        "by_priority": {"low": 1, "medium": 1, "high": 2},
        "overdue": 1,
    }

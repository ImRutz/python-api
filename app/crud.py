"""Task persistence helpers. All SQL lives here; routers stay thin."""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timezone

from .schemas import Task, TaskCreate, TaskReplace, TaskStats, TaskUpdate

COLUMNS = "id, title, description, status, priority, due_date, created_at, updated_at"
_REQUIRED_ON_PATCH = ("title", "description", "status", "priority")


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def _iso(value: datetime | None = None) -> str:
    return (value or _now()).isoformat()


def _row_to_task(row: sqlite3.Row) -> Task:
    return Task(
        id=row["id"],
        title=row["title"],
        description=row["description"],
        status=row["status"],
        priority=row["priority"],
        due_date=date.fromisoformat(row["due_date"]) if row["due_date"] else None,
        created_at=datetime.fromisoformat(row["created_at"]),
        updated_at=datetime.fromisoformat(row["updated_at"]),
    )


def _like_pattern(text: str) -> str:
    """Escape LIKE wildcards so user input is matched literally."""
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def get_task(conn: sqlite3.Connection, task_id: int) -> Task | None:
    row = conn.execute(f"SELECT {COLUMNS} FROM tasks WHERE id = ?", (task_id,)).fetchone()
    return _row_to_task(row) if row else None


def list_tasks(
    conn: sqlite3.Connection,
    *,
    status: str | None = None,
    priority: str | None = None,
    q: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Task], int]:
    where: list[str] = []
    params: list[object] = []

    if status:
        where.append("status = ?")
        params.append(status)
    if priority:
        where.append("priority = ?")
        params.append(priority)
    if q:
        where.append("(title LIKE ? ESCAPE '\\' OR description LIKE ? ESCAPE '\\')")
        pattern = _like_pattern(q)
        params.extend([pattern, pattern])

    clause = f" WHERE {' AND '.join(where)}" if where else ""
    total = conn.execute(f"SELECT COUNT(*) FROM tasks{clause}", params).fetchone()[0]
    rows = conn.execute(
        f"SELECT {COLUMNS} FROM tasks{clause} ORDER BY id DESC LIMIT ? OFFSET ?",
        [*params, limit, offset],
    ).fetchall()
    return [_row_to_task(row) for row in rows], int(total)


def create_task(conn: sqlite3.Connection, data: TaskCreate) -> Task:
    now = _iso()
    cursor = conn.execute(
        """
        INSERT INTO tasks (title, description, status, priority, due_date, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            data.title,
            data.description,
            data.status,
            data.priority,
            data.due_date.isoformat() if data.due_date else None,
            now,
            now,
        ),
    )
    return get_task(conn, int(cursor.lastrowid))


def replace_task(conn: sqlite3.Connection, task_id: int, data: TaskReplace) -> Task | None:
    cursor = conn.execute(
        """
        UPDATE tasks
           SET title = ?, description = ?, status = ?, priority = ?, due_date = ?, updated_at = ?
         WHERE id = ?
        """,
        (
            data.title,
            data.description,
            data.status,
            data.priority,
            data.due_date.isoformat() if data.due_date else None,
            _iso(),
            task_id,
        ),
    )
    return get_task(conn, task_id) if cursor.rowcount else None


def update_task(conn: sqlite3.Connection, task_id: int, data: TaskUpdate) -> Task | None:
    changes = data.model_dump(exclude_unset=True)
    if not changes:
        return get_task(conn, task_id)

    assignments: list[str] = []
    params: list[object] = []
    for field, value in changes.items():
        if field == "due_date":
            value = value.isoformat() if value else None
        assignments.append(f"{field} = ?")
        params.append(value)

    assignments.append("updated_at = ?")
    params.append(_iso())
    params.append(task_id)

    cursor = conn.execute(
        f"UPDATE tasks SET {', '.join(assignments)} WHERE id = ?",
        params,
    )
    return get_task(conn, task_id) if cursor.rowcount else None


def delete_task(conn: sqlite3.Connection, task_id: int) -> bool:
    cursor = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    return cursor.rowcount > 0


def task_stats(conn: sqlite3.Connection) -> TaskStats:
    total = int(conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0])
    by_status = {"todo": 0, "doing": 0, "done": 0}
    by_priority = {"low": 0, "medium": 0, "high": 0}

    for row in conn.execute("SELECT status, COUNT(*) AS n FROM tasks GROUP BY status"):
        by_status[row["status"]] = int(row["n"])
    for row in conn.execute("SELECT priority, COUNT(*) AS n FROM tasks GROUP BY priority"):
        by_priority[row["priority"]] = int(row["n"])

    today = date.today().isoformat()
    overdue = int(
        conn.execute(
            "SELECT COUNT(*) FROM tasks WHERE due_date IS NOT NULL AND due_date < ? AND status != 'done'",
            (today,),
        ).fetchone()[0]
    )
    return TaskStats(total=total, by_status=by_status, by_priority=by_priority, overdue=overdue)

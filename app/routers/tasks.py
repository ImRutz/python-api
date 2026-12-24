"""CRUD endpoints for tasks. Every route requires a bearer token."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request, Response, status

from .. import crud
from ..database import session
from ..schemas import Priority, Status, Task, TaskCreate, TaskList, TaskReplace, TaskStats, TaskUpdate
from ..security import require_token

router = APIRouter(prefix="/api/tasks", tags=["tasks"], dependencies=[Depends(require_token)])

TaskId = Path(ge=1, description="Task identifier")


def get_conn(request: Request) -> Iterator[sqlite3.Connection]:
    with session(request.app.state.settings.database_path) as conn:
        yield conn


def _not_found(task_id: int) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Task {task_id} not found")


@router.get("", response_model=TaskList)
def list_tasks(
    conn: sqlite3.Connection = Depends(get_conn),
    task_status: Status | None = Query(default=None, alias="status"),
    priority: Priority | None = Query(default=None),
    q: str | None = Query(default=None, max_length=120, description="Search in title and description"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> TaskList:
    items, total = crud.list_tasks(
        conn, status=task_status, priority=priority, q=q, limit=limit, offset=offset
    )
    return TaskList(items=items, total=total, limit=limit, offset=offset)


@router.post("", response_model=Task, status_code=status.HTTP_201_CREATED)
def create_task(payload: TaskCreate, conn: sqlite3.Connection = Depends(get_conn)) -> Task:
    return crud.create_task(conn, payload)


@router.get("/stats", response_model=TaskStats)
def task_stats(conn: sqlite3.Connection = Depends(get_conn)) -> TaskStats:
    return crud.task_stats(conn)


@router.get("/{task_id}", response_model=Task)
def get_task(task_id: int = TaskId, conn: sqlite3.Connection = Depends(get_conn)) -> Task:
    task = crud.get_task(conn, task_id)
    if task is None:
        raise _not_found(task_id)
    return task


@router.put("/{task_id}", response_model=Task)
def replace_task(
    payload: TaskReplace, task_id: int = TaskId, conn: sqlite3.Connection = Depends(get_conn)
) -> Task:
    task = crud.replace_task(conn, task_id, payload)
    if task is None:
        raise _not_found(task_id)
    return task


@router.patch("/{task_id}", response_model=Task)
def update_task(
    payload: TaskUpdate, task_id: int = TaskId, conn: sqlite3.Connection = Depends(get_conn)
) -> Task:
    task = crud.update_task(conn, task_id, payload)
    if task is None:
        raise _not_found(task_id)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def delete_task(task_id: int = TaskId, conn: sqlite3.Connection = Depends(get_conn)) -> Response:
    if not crud.delete_task(conn, task_id):
        raise _not_found(task_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

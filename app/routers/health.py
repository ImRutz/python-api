"""Public health and root endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request

from .. import __version__
from ..schemas import Health

router = APIRouter(tags=["health"])


@router.get("/health", response_model=Health)
def health(request: Request) -> Health:
    return Health(
        status="ok",
        service=request.app.state.settings.app_name,
        version=__version__,
    )


@router.get("/", include_in_schema=False)
def root(request: Request) -> dict[str, str]:
    return {
        "service": request.app.state.settings.app_name,
        "version": __version__,
        "docs": "/docs",
        "health": "/health",
        "tasks": "/api/tasks",
    }

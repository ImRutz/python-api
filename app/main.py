"""Application entry point: ``uvicorn app.main:app --reload``."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from . import __version__
from .config import Settings, load_settings
from .database import init_db
from .routers import health, tasks


def create_app(database_path: str | None = None, api_token: str | None = None) -> FastAPI:
    """Build a FastAPI application.

    Args:
        database_path: Override for the SQLite file (defaults to ``DATABASE_PATH`` env).
        api_token: Override for the bearer token (defaults to ``API_TOKEN`` env).
    """
    base = load_settings()
    settings = Settings(
        database_path=database_path or base.database_path,
        api_token=api_token or base.api_token,
        app_name=base.app_name,
        version=base.version,
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        init_db(app.state.settings.database_path)
        yield

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description=(
            "Task management REST API built with FastAPI and SQLite. "
            "Authenticate with `Authorization: Bearer <API_TOKEN>`."
        ),
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.include_router(health.router)
    app.include_router(tasks.router)
    return app


app = create_app()

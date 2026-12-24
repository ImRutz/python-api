"""Runtime configuration, read from environment variables with safe local defaults."""

from __future__ import annotations

import os
from dataclasses import dataclass

DEFAULT_DATABASE_PATH = "tasks.db"
DEFAULT_API_TOKEN = "dev-token"


@dataclass(frozen=True)
class Settings:
    database_path: str
    api_token: str
    app_name: str = "Rutz Python API"
    version: str = "1.0.0"


def load_settings() -> Settings:
    """Build Settings from the current process environment."""
    return Settings(
        database_path=os.getenv("DATABASE_PATH", DEFAULT_DATABASE_PATH),
        api_token=os.getenv("API_TOKEN", DEFAULT_API_TOKEN),
    )

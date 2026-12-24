"""Bearer-token authentication dependency."""

from __future__ import annotations

import secrets

from fastapi import Header, HTTPException, Request, status


def require_token(request: Request, authorization: str | None = Header(default=None)) -> None:
    """Validate ``Authorization: Bearer <token>`` using the configured API token.

    The comparison is constant-time so the token cannot be guessed by timing.
    """
    expected = request.app.state.settings.api_token
    scheme, _, provided = (authorization or "").partition(" ")

    if scheme.lower() != "bearer" or not provided:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not secrets.compare_digest(provided.strip().encode(), expected.encode()):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )

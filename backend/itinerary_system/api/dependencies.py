"""Shared API dependencies and JWT authentication."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from ..models import User
from ..repository import ItineraryRepository
from ..token_service import decode_access_token


bearer_scheme = HTTPBearer(auto_error=False)


def get_repo(request: Request) -> ItineraryRepository:
    """Return the application itinerary repository."""
    return request.app.state.repo


def get_current_user(
    request: Request,
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
) -> User | None:
    """Identify the current user through a validated JWT."""

    if credentials is None:
        return None

    user_id = decode_access_token(
        credentials.credentials,
        request.app.state.secret_key,
    )

    if user_id is not None:
        user = request.app.state.user_repo.get_by_id(user_id)

        if user is not None:
            return user

    raise HTTPException(
        status_code=401,
        detail="Invalid or expired access token.",
        headers={"WWW-Authenticate": "Bearer"},
    )


Repo = Annotated[ItineraryRepository, Depends(get_repo)]
CurrentUser = Annotated[User | None, Depends(get_current_user)]
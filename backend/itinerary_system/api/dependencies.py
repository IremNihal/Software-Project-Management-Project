"""Things every endpoint needs: the repository and the logged-in user."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header, Request

from ..models import Role, User
from ..repository import ItineraryRepository

# Temporary users until real login exists (TECH-03 / missing story M3).
DEMO_USERS = {
    "ed-1": User(id="ed-1", name="Anna", role=Role.EDITOR),
    "ed-2": User(id="ed-2", name="Marco", role=Role.EDITOR),
    "tu-1": User(id="tu-1", name="Lisa", role=Role.TOURIST),
}


def get_repo(request: Request) -> ItineraryRepository:
    """The repository of the running application."""
    return request.app.state.repo


def get_current_user(
    x_user_id: Annotated[
        str | None,
        Header(description="Temporary login: ed-1 or ed-2 (editors), tu-1 (tourist). Empty = not logged in."),
    ] = None,
) -> User | None:
    """Return the logged-in user, or None for a visitor who is not logged in."""
    if not x_user_id:
        return None
    return DEMO_USERS.get(x_user_id.strip())


Repo = Annotated[ItineraryRepository, Depends(get_repo)]
CurrentUser = Annotated[User | None, Depends(get_current_user)]

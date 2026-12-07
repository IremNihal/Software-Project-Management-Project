"""The FastAPI application.

Start the server from the repository folder with:

    python -m uvicorn itinerary_system.api.app:app --reload --app-dir backend

(or, from inside the backend folder, without "--app-dir backend"), then open
http://127.0.0.1:8000/docs in a web browser to try every endpoint.
"""

from __future__ import annotations

import importlib
import pkgutil
import os
import secrets

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


from .. import errors
from ..models import Role
from ..repository import ItineraryRepository
from ..user_repository import UserRepository
from . import routes

DESCRIPTION = """
Tourist Itinerary Management System.

Authentication is implemented using JWT access tokens.

1. Authenticate using POST /auth/login.
2. Copy the returned access token.
3. Click Authorize and enter the access token.
4. Access endpoints according to your assigned role.

Supported roles:
- Editor
- Operator
- Tourist

Public itinerary browsing does not require authentication.

Data and user accounts are currently stored in memory.
"""

def create_initial_users() -> UserRepository:
    """Initialize development accounts from environment variables."""

    repository = UserRepository()

    accounts = [
        ("ed-1", "anna", "Anna", Role.EDITOR, "ANNA_PASSWORD"),
        ("ed-2", "marco", "Marco", Role.EDITOR, "MARCO_PASSWORD"),
        ("op-1", "operator", "Operator", Role.OPERATOR, "OPERATOR_PASSWORD"),
        ("tu-1", "lisa", "Lisa", Role.TOURIST, "LISA_PASSWORD"),
    ]

    for user_id, username, name, role, variable in accounts:
        password = os.environ.get(variable)

        if password:
            repository.create_user(
                user_id, username, name, password, role
            )

    return repository

def _add_error_handlers(app: FastAPI) -> None:
    """Turn the errors of the user-story modules into HTTP answers."""

    @app.exception_handler(errors.ValidationError)
    def invalid_data(request: Request, exc: errors.ValidationError):
        return JSONResponse(status_code=422, content={"detail": str(exc), "problems": exc.problems})

    @app.exception_handler(errors.PermissionDeniedError)
    def forbidden(request: Request, exc: errors.PermissionDeniedError):
        return JSONResponse(status_code=403, content={"detail": str(exc)})

    @app.exception_handler(errors.NotFoundError)
    def not_found(request: Request, exc: errors.NotFoundError):
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(errors.InvalidStatusError)
    def wrong_status(request: Request, exc: errors.InvalidStatusError):
        return JSONResponse(status_code=409, content={"detail": str(exc)})


def create_app(
    repo: ItineraryRepository | None = None,
    user_repo: UserRepository | None = None,
    secret_key: str | None = None,
) -> FastAPI:
    """Build the application. Tests call this to get a fresh, empty system."""
    app = FastAPI(
        title="Tourist Itinerary Management API",
        version="sprint-1",
        description=DESCRIPTION,
    )
    app.state.repo = repo if repo is not None else ItineraryRepository()
    app.state.user_repo = (
        user_repo if user_repo is not None else create_initial_users()
    )

    app.state.secret_key = (
        secret_key
        or os.environ.get("JWT_SECRET_KEY")
        or secrets.token_hex(32)
    )
    _add_error_handlers(app)

    # Add the endpoints of every user story found in the routes/ folder.
    for module_info in sorted(pkgutil.iter_modules(routes.__path__), key=lambda m: m.name):
        module = importlib.import_module(f"{routes.__name__}.{module_info.name}")
        app.include_router(module.router)
    return app


app = create_app()

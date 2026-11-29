"""The FastAPI application.

Start the server from the repository folder with:

    python -m uvicorn itinerary_system.api.app:app --reload --app-dir backend

(or, from inside the backend folder, without "--app-dir backend"), then open
http://127.0.0.1:8000/docs in a web browser to try every endpoint.
"""

from __future__ import annotations

import importlib
import pkgutil

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .. import errors
from ..repository import ItineraryRepository
from . import routes

DESCRIPTION = """
Tourist Itinerary Management System - Sprint 1.

**Temporary login (until TECH-03):** put one of these values in the
`x-user-id` field of an endpoint:

* `ed-1` - Anna, editor (Editor A in the Sprint 1 test plan)
* `ed-2` - Marco, editor (Editor B)
* `tu-1` - Lisa, tourist

Leave it empty to act as a visitor who is not logged in.
Data is kept in memory: it is lost when the server stops.
"""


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


def create_app(repo: ItineraryRepository | None = None) -> FastAPI:
    """Build the application. Tests call this to get a fresh, empty system."""
    app = FastAPI(
        title="Tourist Itinerary Management API",
        version="sprint-1",
        description=DESCRIPTION,
    )
    app.state.repo = repo if repo is not None else ItineraryRepository()
    _add_error_handlers(app)

    # Add the endpoints of every user story found in the routes/ folder.
    for module_info in sorted(pkgutil.iter_modules(routes.__path__), key=lambda m: m.name):
        module = importlib.import_module(f"{routes.__name__}.{module_info.name}")
        app.include_router(module.router)
    return app


app = create_app()

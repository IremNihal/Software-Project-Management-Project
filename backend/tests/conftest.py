"""Shared test fixtures.

A *fixture* is a ready-made object that pytest gives to any test function
that asks for it by name. Example: ``def test_x(repo, editor): ...``
receives a fresh empty repository and a logged-in editor.
"""

import pytest
from fastapi.testclient import TestClient

from itinerary_system.api.app import create_app
from itinerary_system.models import Role, User
from itinerary_system.repository import ItineraryRepository
from itinerary_system.us01_create_itinerary import create_draft_itinerary

VALID_ITINERARY = {
    "title": "Abbeys and Medieval Villages",
    "theme": "Medieval heritage",
    "description": "A route through abbeys, villages and fortresses of the Middle Ages.",
    "geographic_area": "Umbria, Italy",
}


@pytest.fixture
def repo():
    """A new, empty repository for every test."""
    return ItineraryRepository()


@pytest.fixture
def editor():
    """A logged-in editor."""
    return User(id="ed-1", name="Anna", role=Role.EDITOR)


@pytest.fixture
def other_editor():
    """Another logged-in editor (not responsible for the test itinerary)."""
    return User(id="ed-2", name="Marco", role=Role.EDITOR)


@pytest.fixture
def logged_out_editor():
    """An editor who is not logged in."""
    return User(id="ed-3", name="Paolo", role=Role.EDITOR, is_authenticated=False)


@pytest.fixture
def tourist():
    """A logged-in tourist (not an editor)."""
    return User(id="tu-1", name="Lisa", role=Role.TOURIST)


@pytest.fixture
def itinerary_data():
    """Valid data for a new itinerary (a fresh copy for every test)."""
    return dict(VALID_ITINERARY)


@pytest.fixture
def draft(repo, editor, itinerary_data):
    """A saved Draft itinerary created by ``editor``."""
    return create_draft_itinerary(editor, repo, **itinerary_data)


# --- Fixtures for the REST API tests (tests/test_usXX_api.py) ---------------
# The API uses a temporary login: the "X-User-Id" header names the user.

AS_EDITOR = {"X-User-Id": "ed-1"}  # Anna, editor
AS_OTHER_EDITOR = {"X-User-Id": "ed-2"}  # Marco, editor
AS_TOURIST = {"X-User-Id": "tu-1"}  # Lisa, tourist


@pytest.fixture
def client():
    """A test browser talking to a fresh, empty API."""
    return TestClient(create_app())


@pytest.fixture
def as_editor():
    return dict(AS_EDITOR)


@pytest.fixture
def as_other_editor():
    return dict(AS_OTHER_EDITOR)


@pytest.fixture
def as_tourist():
    return dict(AS_TOURIST)


@pytest.fixture
def api_draft(client, as_editor, itinerary_data):
    """A draft itinerary created through the API by Anna (the JSON answer)."""
    response = client.post("/editor/itineraries", json=itinerary_data, headers=as_editor)
    assert response.status_code == 201
    return response.json()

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
from itinerary_system.user_repository import UserRepository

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


# --- Fixtures for the REST API tests ----------------------

TEST_PASSWORD = "ExampleTest123"


@pytest.fixture
def user_repo():
    """A fresh repository containing test accounts."""
    repository = UserRepository()

    repository.create_user(
        "ed-1", "anna", "Anna", TEST_PASSWORD, Role.EDITOR
    )

    repository.create_user(
        "ed-2", "marco", "Marco", TEST_PASSWORD, Role.EDITOR
    )

    repository.create_user(
        "tu-1", "lisa", "Lisa", TEST_PASSWORD, Role.TOURIST
    )

    repository.create_user(
        "op-1", "operator", "Operator", TEST_PASSWORD, Role.OPERATOR
    )

    return repository


@pytest.fixture
def client(user_repo):
    """A test client connected to a fresh application."""
    with TestClient(create_app(user_repo=user_repo)) as test_client:
        yield test_client


def login_headers(client, username):
    """Authenticate a test user and return Bearer headers."""
    response = client.post(
        "/auth/login",
        json={
            "username": username,
            "password": TEST_PASSWORD,
        },
    )

    assert response.status_code == 200

    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def as_editor(client):
    return login_headers(client, "anna")


@pytest.fixture
def as_other_editor(client):
    return login_headers(client, "marco")


@pytest.fixture
def as_tourist(client):
    return login_headers(client, "lisa")


@pytest.fixture
def as_operator(client):
    return login_headers(client, "operator")


@pytest.fixture
def api_draft(client, as_editor, itinerary_data):
    """A draft itinerary created through the API by Anna."""
    response = client.post(
        "/editor/itineraries",
        json=itinerary_data,
        headers=as_editor,
    )

    assert response.status_code == 201
    return response.json()

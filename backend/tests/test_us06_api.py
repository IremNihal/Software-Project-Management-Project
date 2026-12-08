"""REST API tests for US06 - Manage participation."""

import pytest


@pytest.fixture
def api_published(client, as_editor, api_draft):
    """Create and publish an itinerary through the API."""

    itinerary_id = api_draft["id"]

    for n in range(1, 3):
        response = client.post(
            f"/editor/itineraries/{itinerary_id}/stops",
            json={
                "name": f"Stop {n}",
                "description": f"Place {n}",
                "latitude": 43.0 + n / 100,
                "longitude": 12.6,
            },
            headers=as_editor,
        )
        assert response.status_code == 201

    response = client.post(
        f"/editor/itineraries/{itinerary_id}/publish",
        headers=as_editor,
    )

    assert response.status_code == 200
    assert response.json()["participation"] == "Closed"

    return response.json()


def change_participation(client, itinerary, headers, status):
    return client.patch(
        f"/editor/itineraries/{itinerary['id']}/participation",
        json={"participation": status},
        headers=headers,
    )


def test_ac01_editor_opens_participation(
    client, as_editor, api_published
):
    response = change_participation(
        client, api_published, as_editor, "Open"
    )

    assert response.status_code == 200
    assert response.json()["participation"] == "Open"

    saved = client.app.state.repo.get(api_published["id"])
    assert saved.participation.value == "Open"


def test_editor_closes_participation(
    client, as_editor, api_published
):
    opened = change_participation(
        client, api_published, as_editor, "Open"
    )
    assert opened.status_code == 200

    response = change_participation(
        client, api_published, as_editor, "Closed"
    )

    assert response.status_code == 200
    assert response.json()["participation"] == "Closed"

    saved = client.app.state.repo.get(api_published["id"])
    assert saved.participation.value == "Closed"


def test_ac04_publication_status_remains_unchanged(
    client, as_editor, api_published
):
    for status in ["Open", "Closed"]:
        response = change_participation(
            client, api_published, as_editor, status
        )

        assert response.status_code == 200
        assert response.json()["status"] == "Published"
        assert response.json()["stops"] == api_published["stops"]
        assert response.json()["published_at"] == api_published["published_at"]


def test_ac05_other_editor_gets_403(
    client, as_other_editor, api_published
):
    response = change_participation(
        client, api_published, as_other_editor, "Open"
    )

    assert response.status_code == 403


def test_ac05_operator_gets_403(
    client, as_operator, api_published
):
    response = change_participation(
        client, api_published, as_operator, "Open"
    )

    assert response.status_code == 403


def test_ac05_tourist_gets_403(
    client, as_tourist, api_published
):
    response = change_participation(
        client, api_published, as_tourist, "Open"
    )

    assert response.status_code == 403


def test_ac05_unauthenticated_user_gets_403(
    client, api_published
):
    response = change_participation(
        client, api_published, {}, "Open"
    )

    assert response.status_code == 403


def test_draft_itinerary_gets_409(
    client, as_editor, api_draft
):
    response = change_participation(
        client, api_draft, as_editor, "Open"
    )

    assert response.status_code == 409


def test_invalid_participation_status_gets_422(
    client, as_editor, api_published
):
    response = change_participation(
        client, api_published, as_editor, "Invalid"
    )

    assert response.status_code == 422


def test_unknown_itinerary_gets_404(client, as_editor):
    response = change_participation(
        client, {"id": "unknown"}, as_editor, "Open"
    )

    assert response.status_code == 404


def test_published_itinerary_remains_in_public_catalog(
    client, as_editor, api_published
):
    for status in ["Open", "Closed"]:
        response = change_participation(
            client, api_published, as_editor, status
        )

        assert response.status_code == 200

        public_response = client.get(
            f"/catalog/{api_published['id']}"
        )

        assert public_response.status_code == 200
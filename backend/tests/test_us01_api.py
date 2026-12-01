"""REST API tests for US01 - Create draft itinerary (issue #1).

The rules themselves are tested in test_us01_create_itinerary.py; these tests
check that the endpoints use them and answer with the right HTTP status.
"""

import pytest


def test_ac01_editor_creates_itinerary_through_the_api(client, as_editor, itinerary_data):
    response = client.post("/editor/itineraries", json=itinerary_data, headers=as_editor)

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Abbeys and Medieval Villages"
    assert body["geographic_area"] == "Umbria, Italy"


def test_ac01_visitor_who_is_not_logged_in_gets_403(client, itinerary_data):
    response = client.post("/editor/itineraries", json=itinerary_data)

    assert response.status_code == 403


def test_ac01_tourist_gets_403(client, as_tourist, itinerary_data):
    response = client.post("/editor/itineraries", json=itinerary_data, headers=as_tourist)

    assert response.status_code == 403


def test_ac02_new_itinerary_is_draft_and_closed(api_draft):
    assert api_draft["status"] == "Draft"
    assert api_draft["participation"] == "Closed"
    assert api_draft["published_at"] is None


def test_ac03_identifier_and_responsible_editor_are_returned(client, as_editor, itinerary_data):
    first = client.post("/editor/itineraries", json=itinerary_data, headers=as_editor).json()
    second = client.post("/editor/itineraries", json=itinerary_data, headers=as_editor).json()

    assert first["id"] != second["id"]
    assert first["editor_id"] == "ed-1"


@pytest.mark.parametrize("field", ["title", "theme", "description", "geographic_area"])
def test_ac04_missing_field_gives_422_with_the_problem(client, as_editor, itinerary_data, field):
    del itinerary_data[field]

    response = client.post("/editor/itineraries", json=itinerary_data, headers=as_editor)

    assert response.status_code == 422
    assert f"The {field.replace('_', ' ')} is mandatory." in response.json()["problems"]
    assert client.get("/editor/itineraries", headers=as_editor).json() == []  # nothing saved


def test_ac05_editor_reopens_the_draft(client, as_editor, api_draft):
    response = client.get(f"/editor/itineraries/{api_draft['id']}", headers=as_editor)

    assert response.status_code == 200
    assert response.json()["title"] == api_draft["title"]


def test_ac05_editor_lists_own_drafts(client, as_editor, as_other_editor, api_draft):
    assert [it["id"] for it in client.get("/editor/itineraries", headers=as_editor).json()] == [
        api_draft["id"]
    ]
    assert client.get("/editor/itineraries", headers=as_other_editor).json() == []


def test_ac05_other_editor_gets_403(client, as_other_editor, api_draft):
    response = client.get(f"/editor/itineraries/{api_draft['id']}", headers=as_other_editor)

    assert response.status_code == 403


def test_ac05_unknown_itinerary_gives_404(client, as_editor):
    response = client.get("/editor/itineraries/ITN-9999", headers=as_editor)

    assert response.status_code == 404

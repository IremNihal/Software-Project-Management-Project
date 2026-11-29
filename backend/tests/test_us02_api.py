"""REST API tests for US02 - Add and edit geolocated fixed stops (issue #6)."""

import pytest

ABBEY = {
    "name": "Santa Maria Abbey",
    "description": "Benedictine abbey founded in the 11th century.",
    "latitude": 43.07,
    "longitude": 12.62,
}


def stops_url(itinerary):
    return f"/editor/itineraries/{itinerary['id']}/stops"


def test_ac01_editor_adds_a_stop(client, as_editor, api_draft):
    response = client.post(stops_url(api_draft), json=ABBEY, headers=as_editor)

    assert response.status_code == 201
    assert response.json()["name"] == "Santa Maria Abbey"
    assert response.json()["id"]


def test_ac01_stop_without_name_gives_422(client, as_editor, api_draft):
    response = client.post(stops_url(api_draft), json={**ABBEY, "name": ""}, headers=as_editor)

    assert response.status_code == 422
    assert "The stop name is mandatory." in response.json()["problems"]


def test_ac02_stop_appears_in_list_and_on_map(client, as_editor, api_draft):
    stop = client.post(stops_url(api_draft), json=ABBEY, headers=as_editor).json()

    stops = client.get(stops_url(api_draft), headers=as_editor).json()
    markers = client.get(f"/editor/itineraries/{api_draft['id']}/map", headers=as_editor).json()

    assert [s["id"] for s in stops] == [stop["id"]]
    assert markers == [{"number": 1, "stop_id": stop["id"], "label": "Santa Maria Abbey",
                        "latitude": 43.07, "longitude": 12.62}]


def test_ac03_edited_stop_shows_the_changes(client, as_editor, api_draft):
    stop = client.post(stops_url(api_draft), json=ABBEY, headers=as_editor).json()

    response = client.patch(f"{stops_url(api_draft)}/{stop['id']}",
                            json={"name": "Abbey cloister", "latitude": 43.08}, headers=as_editor)

    assert response.status_code == 200
    saved = client.get(stops_url(api_draft), headers=as_editor).json()[0]
    assert (saved["name"], saved["latitude"], saved["longitude"]) == ("Abbey cloister", 43.08, 12.62)


def test_ac03_unknown_stop_gives_404(client, as_editor, api_draft):
    response = client.patch(f"{stops_url(api_draft)}/STP-9999", json={"name": "X"}, headers=as_editor)

    assert response.status_code == 404


@pytest.mark.parametrize("latitude, longitude", [(91, 0), (-91, 0), (0, 181), (0, -181)])
def test_ac04_coordinates_out_of_range_give_422(client, as_editor, api_draft, latitude, longitude):
    data = {**ABBEY, "latitude": latitude, "longitude": longitude}

    response = client.post(stops_url(api_draft), json=data, headers=as_editor)

    assert response.status_code == 422
    assert client.get(stops_url(api_draft), headers=as_editor).json() == []


def test_ac04_coordinates_that_are_not_numbers_give_422(client, as_editor, api_draft):
    response = client.post(stops_url(api_draft), json={**ABBEY, "latitude": "abc"}, headers=as_editor)

    assert response.status_code == 422


def test_ac05_other_editor_gets_403(client, as_editor, as_other_editor, api_draft):
    stop = client.post(stops_url(api_draft), json=ABBEY, headers=as_editor).json()

    add = client.post(stops_url(api_draft), json=ABBEY, headers=as_other_editor)
    edit = client.patch(f"{stops_url(api_draft)}/{stop['id']}", json={"name": "X"},
                        headers=as_other_editor)

    assert (add.status_code, edit.status_code) == (403, 403)
    assert len(client.get(stops_url(api_draft), headers=as_editor).json()) == 1

"""REST API tests for US03 - Order fixed stops and calculate segments (issue #7)."""

import pytest


@pytest.fixture
def stop_ids(client, as_editor, api_draft):
    """Add stops A, B, C to the draft through the API and return their ids."""
    url = f"/editor/itineraries/{api_draft['id']}/stops"
    data = [("A", 43.07, 12.62), ("B", 43.01, 12.70), ("C", 42.95, 12.85)]
    return [
        client.post(url, json={"name": name, "description": f"Stop {name}",
                               "latitude": lat, "longitude": lon}, headers=as_editor).json()["id"]
        for name, lat, lon in data
    ]


def order_url(itinerary):
    return f"/editor/itineraries/{itinerary['id']}/stops/order"


def saved_names(client, headers, itinerary):
    stops = client.get(f"/editor/itineraries/{itinerary['id']}/stops", headers=headers).json()
    return [stop["name"] for stop in stops]


def test_ac01_ac02_new_order_is_saved_and_shown(client, as_editor, api_draft, stop_ids):
    a, b, c = stop_ids

    response = client.put(order_url(api_draft), json={"stop_ids": [c, a, b]}, headers=as_editor)

    assert response.status_code == 200
    assert saved_names(client, as_editor, api_draft) == ["C", "A", "B"]


def test_ac03_duplicate_stop_gives_422_and_keeps_the_order(client, as_editor, api_draft, stop_ids):
    a, b, c = stop_ids

    response = client.put(order_url(api_draft), json={"stop_ids": [a, a, b, c]}, headers=as_editor)

    assert response.status_code == 422
    assert f"Stop '{a}' appears more than once in the new order." in response.json()["problems"]
    assert saved_names(client, as_editor, api_draft) == ["A", "B", "C"]


def test_ac03_unknown_stop_gives_422(client, as_editor, api_draft, stop_ids):
    response = client.put(order_url(api_draft), json={"stop_ids": stop_ids + ["STP-9999"]},
                          headers=as_editor)

    assert response.status_code == 422


def test_ac04_segments_are_returned_and_recalculated(client, as_editor, api_draft, stop_ids):
    a, b, c = stop_ids

    returned = client.put(order_url(api_draft), json={"stop_ids": [b, c, a]}, headers=as_editor).json()
    current = client.get(f"/editor/itineraries/{api_draft['id']}/segments", headers=as_editor).json()

    assert [(s["from_stop_id"], s["to_stop_id"]) for s in returned] == [(b, c), (c, a)]
    assert current == returned
    assert all(s["distance_km"] > 0 for s in current)


def test_ac05_stop_data_is_unchanged(client, as_editor, api_draft, stop_ids):
    url = f"/editor/itineraries/{api_draft['id']}/stops"
    before = {s["id"]: s for s in client.get(url, headers=as_editor).json()}

    client.put(order_url(api_draft), json={"stop_ids": list(reversed(stop_ids))}, headers=as_editor)

    after = {s["id"]: s for s in client.get(url, headers=as_editor).json()}
    assert after == before


def test_other_editor_gets_403(client, as_other_editor, api_draft, stop_ids):
    response = client.put(order_url(api_draft), json={"stop_ids": stop_ids}, headers=as_other_editor)

    assert response.status_code == 403

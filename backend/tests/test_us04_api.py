"""REST API tests for US04 - Publish itinerary (issue #8)."""

from itinerary_system.models import ItineraryStatus


def add_stops(client, headers, itinerary, how_many):
    url = f"/editor/itineraries/{itinerary['id']}/stops"
    return [
        client.post(url, json={"name": f"Stop {n}", "description": f"Place {n}",
                               "latitude": 43.0 + n / 100, "longitude": 12.6},
                    headers=headers).json()["id"]
        for n in range(1, how_many + 1)
    ]


def publish(client, headers, itinerary):
    return client.post(f"/editor/itineraries/{itinerary['id']}/publish", headers=headers)


def test_ac01_ac05_check_lists_what_is_missing(client, as_editor, api_draft):
    add_stops(client, as_editor, api_draft, 1)

    check = client.get(f"/editor/itineraries/{api_draft['id']}/publication-check",
                       headers=as_editor).json()

    assert check == {
        "ready": False,
        "shortcomings": ["At least 2 valid fixed stops are needed (this itinerary has 1)."],
    }


def test_ac05_publishing_an_incomplete_itinerary_gives_422(client, as_editor, api_draft):
    response = publish(client, as_editor, api_draft)

    assert response.status_code == 422
    assert response.json()["problems"] == [
        "At least 2 valid fixed stops are needed (this itinerary has 0)."
    ]


def test_ac02_confirmed_publication_changes_the_status(client, as_editor, api_draft):
    add_stops(client, as_editor, api_draft, 2)
    assert client.get(f"/editor/itineraries/{api_draft['id']}/publication-check",
                      headers=as_editor).json()["ready"] is True

    response = publish(client, as_editor, api_draft)

    assert response.status_code == 200
    assert response.json()["status"] == "Published"
    assert response.json()["published_at"] is not None


def test_ac02_publishing_twice_gives_409(client, as_editor, api_draft):
    add_stops(client, as_editor, api_draft, 2)
    publish(client, as_editor, api_draft)

    assert publish(client, as_editor, api_draft).status_code == 409


def test_ac02_other_editor_cannot_publish(client, as_editor, as_other_editor, api_draft):
    add_stops(client, as_editor, api_draft, 2)

    assert publish(client, as_other_editor, api_draft).status_code == 403


def test_ac03_published_itinerary_is_in_the_catalog(client, as_editor, api_draft):
    add_stops(client, as_editor, api_draft, 2)
    publish(client, as_editor, api_draft)

    published = client.app.state.repo.find_by_status(ItineraryStatus.PUBLISHED)

    assert [it.id for it in published] == [api_draft["id"]]


def test_ac04_stops_keep_their_order_and_cannot_change(client, as_editor, api_draft):
    a, b, c = add_stops(client, as_editor, api_draft, 3)
    client.put(f"/editor/itineraries/{api_draft['id']}/stops/order",
               json={"stop_ids": [c, a, b]}, headers=as_editor)

    body = publish(client, as_editor, api_draft).json()
    late_stop = client.post(f"/editor/itineraries/{api_draft['id']}/stops",
                            json={"name": "Late", "description": "Too late",
                                  "latitude": 43.5, "longitude": 12.5}, headers=as_editor)

    assert [stop["id"] for stop in body["stops"]] == [c, a, b]
    assert late_stop.status_code == 409


def test_ac06_participation_stays_closed(client, as_editor, api_draft):
    add_stops(client, as_editor, api_draft, 2)

    assert publish(client, as_editor, api_draft).json()["participation"] == "Closed"

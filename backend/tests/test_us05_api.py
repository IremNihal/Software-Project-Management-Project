"""REST API tests for US05 - Browse published thematic itineraries (issue #9)."""

from itinerary_system.us05_browse_itineraries import NO_ITINERARIES_MESSAGE, NOT_AVAILABLE_MESSAGE


def make_itinerary(client, headers, title, publish=True):
    """Create an itinerary with stops A, B, C (saved in the order C, A, B) through the API."""
    itinerary = client.post("/editor/itineraries", headers=headers, json={
        "title": title, "theme": "Medieval heritage",
        "description": "A route through abbeys and villages.", "geographic_area": "Umbria, Italy",
    }).json()
    url = f"/editor/itineraries/{itinerary['id']}"
    ids = [
        client.post(f"{url}/stops", headers=headers, json={
            "name": name, "description": f"Stop {name}", "latitude": lat, "longitude": 12.6,
        }).json()["id"]
        for name, lat in (("A", 43.07), ("B", 43.01), ("C", 42.95))
    ]
    client.put(f"{url}/stops/order", headers=headers, json={"stop_ids": [ids[2], ids[0], ids[1]]})
    if publish:
        client.post(f"{url}/publish", headers=headers)
    return itinerary["id"]


def test_ac01_catalog_needs_no_login(client, as_editor):
    itinerary_id = make_itinerary(client, as_editor, "Abbeys")

    response = client.get("/catalog")  # no X-User-Id header

    assert response.status_code == 200
    assert [item["id"] for item in response.json()["items"]] == [itinerary_id]


def test_ac02_items_show_title_theme_and_short_description(client, as_editor):
    make_itinerary(client, as_editor, "Abbeys")

    item = client.get("/catalog").json()["items"][0]

    assert set(item) == {"id", "title", "theme", "short_description"}
    assert (item["title"], item["theme"]) == ("Abbeys", "Medieval heritage")


def test_ac03_detail_shows_description_stops_in_order_and_map(client, as_editor):
    itinerary_id = make_itinerary(client, as_editor, "Abbeys")

    detail = client.get(f"/catalog/{itinerary_id}").json()

    assert detail["description"] == "A route through abbeys and villages."
    assert [(s["position"], s["name"]) for s in detail["stops"]] == [(1, "C"), (2, "A"), (3, "B")]
    assert [(m["number"], m["label"], m["latitude"]) for m in detail["map_markers"]] == [
        (1, "C", 42.95), (2, "A", 43.07), (3, "B", 43.01)
    ]
    assert len(detail["segments"]) == 2


def test_ac03_map_page_opens_in_the_browser(client, as_editor):
    itinerary_id = make_itinerary(client, as_editor, "Abbeys")

    response = client.get(f"/catalog/{itinerary_id}/map")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "leaflet" in response.text and '"label": "C"' in response.text


def test_ac04_drafts_are_not_listed_and_cannot_be_opened(client, as_editor):
    published_id = make_itinerary(client, as_editor, "Published route")
    draft_id = make_itinerary(client, as_editor, "Secret draft", publish=False)

    ids = [item["id"] for item in client.get("/catalog").json()["items"]]
    detail = client.get(f"/catalog/{draft_id}")
    map_page = client.get(f"/catalog/{draft_id}/map")

    assert ids == [published_id]
    assert (detail.status_code, detail.json()["detail"]) == (404, NOT_AVAILABLE_MESSAGE)
    assert map_page.status_code == 404


def test_ac05_empty_catalog_shows_a_message(client):
    body = client.get("/catalog").json()

    assert body == {"items": [], "message": NO_ITINERARIES_MESSAGE}

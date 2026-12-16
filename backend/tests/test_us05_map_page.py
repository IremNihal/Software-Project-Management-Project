"""Tests for the US05 map page (issue #9): text from users is shown, never run.

Leaflet shows tooltip text as HTML, so a stop name such as
``<img src=x onerror=alert(1)>`` would run as script if it were not escaped.
"""

import html
import json

from itinerary_system.map_page import render_map_html

ATTACK_NAME = "<img src=x onerror=alert(1)>"
SCRIPT_BREAK_NAME = "</script><script>alert(1)</script>"


def marker(number, label, latitude=43.07, longitude=12.62):
    return {"number": number, "label": label, "latitude": latitude, "longitude": longitude}


def stops_in_page(page):
    """Return the stop list that the page's script receives."""
    start = page.index("const stops = ") + len("const stops = ")
    end = page.index(";\n", start)
    return json.loads(page[start:end])


def test_normal_stop_names_are_shown_unchanged():
    page = render_map_html("Abbeys", "Medieval heritage", [marker(1, "Santa Maria Abbey")])

    assert stops_in_page(page)[0]["label"] == "Santa Maria Abbey"


def test_html_in_a_stop_name_is_escaped_before_leaflet_shows_it():
    page = render_map_html("Abbeys", "Medieval heritage", [marker(1, ATTACK_NAME)])

    assert stops_in_page(page)[0]["label"] == html.escape(ATTACK_NAME)
    assert "<img" not in page


def test_a_stop_name_cannot_close_the_script_block():
    page = render_map_html("Abbeys", "Medieval heritage", [marker(1, SCRIPT_BREAK_NAME)])

    # Only the two real script tags of the page are closed: Leaflet and the map script.
    assert page.count("</script>") == 2
    assert stops_in_page(page)[0]["label"] == html.escape(SCRIPT_BREAK_NAME)


def test_html_in_title_and_theme_is_escaped():
    page = render_map_html(ATTACK_NAME, "Medieval heritage", [])

    assert "<img" not in page
    assert html.escape(ATTACK_NAME) in page


def test_map_page_from_the_api_escapes_a_stop_name(client, as_editor):
    itinerary = client.post("/editor/itineraries", headers=as_editor, json={
        "title": "Abbeys", "theme": "Medieval heritage",
        "description": "A route through abbeys and villages.", "geographic_area": "Umbria, Italy",
    }).json()
    url = f"/editor/itineraries/{itinerary['id']}"
    for name, latitude in ((ATTACK_NAME, 43.07), ("Spello Village", 42.99)):
        client.post(f"{url}/stops", headers=as_editor, json={
            "name": name, "description": "A stop.", "latitude": latitude, "longitude": 12.6,
        })
    client.post(f"{url}/publish", headers=as_editor)

    response = client.get(f"/catalog/{itinerary['id']}/map")

    assert response.status_code == 200
    assert "<img" not in response.text
    assert [stop["label"] for stop in stops_in_page(response.text)] == [
        html.escape(ATTACK_NAME), "Spello Village"
        ]
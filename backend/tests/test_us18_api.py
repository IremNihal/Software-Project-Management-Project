"""API integration tests for US18 - Visualize the personalized itinerary on a map."""

import pytest

from conftest import TEST_PASSWORD, login_headers
from itinerary_system.models import Role
from test_us07_api import api_open_itinerary, proposal_payload


def _create_approved(
    client, as_editor, as_operator, it_id, payload, title, lat, lon, price_type, price
):
    body = {
        **payload,
        "title": title,
        "latitude": lat,
        "longitude": lon,
        "price_type": price_type,
        "price": price,
    }
    created = client.post(
        f"/operator/itineraries/{it_id}/proposals",
        json=body,
        headers=as_operator,
    )
    assert created.status_code == 201
    prop_id = created.json()["id"]

    approved = client.post(
        f"/editor/itineraries/{it_id}/proposals/{prop_id}/approve",
        headers=as_editor,
    )
    assert approved.status_code == 200
    return prop_id


def test_ac01_to_ac06_personalized_map_data_and_html_via_api(
    client, as_editor, as_operator, as_tourist, api_open_itinerary, proposal_payload
):
    it_id = api_open_itinerary["id"]

    exp1 = _create_approved(
        client, as_editor, as_operator, it_id, proposal_payload,
        "Wine Tasting", 43.08, 12.52, "Paid", "20.00",
    )
    exp2 = _create_approved(
        client, as_editor, as_operator, it_id, proposal_payload,
        "Olive Mill Walk", 43.10, 12.55, "Free", None,
    )
    unselected = _create_approved(
        client, as_editor, as_operator, it_id, proposal_payload,
        "Unselected Helicopter Tour", 43.15, 12.62, "Paid", "220.00",
    )

    # AC01 & AC06: Initial map with no selected experiences shows fixed stops in route order
    init_data_resp = client.get(
        f"/tourist/itineraries/{it_id}/personalization/map/data",
        headers=as_tourist,
    )
    assert init_data_resp.status_code == 200
    init_data = init_data_resp.json()
    assert [m["number"] for m in init_data["fixed_stop_markers"]] == [1, 2]
    assert init_data["selected_experience_markers"] == []
    assert init_data["driving_directions_included"] is False
    assert init_data["route_optimization_applied"] is False

    # Select exp1 and exp2 (AC02, AC03, AC04, AC05)
    assert (
        client.post(
            f"/tourist/itineraries/{it_id}/personalization/experiences/{exp1}",
            headers=as_tourist,
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/tourist/itineraries/{it_id}/personalization/experiences/{exp2}",
            headers=as_tourist,
        ).status_code
        == 200
    )

    data_resp = client.get(
        f"/tourist/itineraries/{it_id}/personalization/map/data",
        headers=as_tourist,
    )
    assert data_resp.status_code == 200
    map_data = data_resp.json()

    # AC01: fixed stops unchanged and in route order
    assert map_data["fixed_stop_markers"] == init_data["fixed_stop_markers"]
    assert all(m["highlighted"] is False for m in map_data["fixed_stop_markers"])

    # AC02, AC03, AC05: selected experiences highlighted & traceable; unselected excluded
    selected_ids = [
        m["experience_id"] for m in map_data["selected_experience_markers"]
    ]
    assert selected_ids == [exp1, exp2]
    assert unselected not in selected_ids
    for marker in map_data["selected_experience_markers"]:
        assert marker["element_type"] == "optional_experience"
        assert marker["highlighted"] is True
        assert marker["marker_style"] != map_data["fixed_stop_markers"][0]["marker_style"]

    # HTML map endpoint renders Leaflet map with fixed stops and highlighted selected experiences
    html_resp = client.get(
        f"/tourist/itineraries/{it_id}/personalization/map",
        headers=as_tourist,
    )
    assert html_resp.status_code == 200
    assert "text/html" in html_resp.headers["content-type"]
    assert "highlighted-experience-marker" in html_resp.text
    assert exp1 in html_resp.text
    assert exp2 in html_resp.text
    assert unselected not in html_resp.text

    # AC04: Deselect exp1 -> map data and HTML update immediately
    assert (
        client.delete(
            f"/tourist/itineraries/{it_id}/personalization/experiences/{exp1}",
            headers=as_tourist,
        ).status_code
        == 200
    )
    after_data = client.get(
        f"/tourist/itineraries/{it_id}/personalization/map/data",
        headers=as_tourist,
    ).json()
    assert [
        m["experience_id"] for m in after_data["selected_experience_markers"]
    ] == [exp2]

    after_html = client.get(
        f"/tourist/itineraries/{it_id}/personalization/map",
        headers=as_tourist,
    ).text
    assert exp1 not in after_html
    assert exp2 in after_html

    # Existing public US05 map endpoint continues to work unchanged
    public_map = client.get(f"/catalog/{it_id}/map")
    assert public_map.status_code == 200
    assert "text/html" in public_map.headers["content-type"]


def test_map_isolation_between_tourists_via_api(
    client,
    user_repo,
    as_editor,
    as_operator,
    as_tourist,
    api_open_itinerary,
    proposal_payload,
):
    it_id = api_open_itinerary["id"]
    exp_id = _create_approved(
        client, as_editor, as_operator, it_id, proposal_payload,
        "Cellar Tour", 43.09, 12.53, "Paid", "25.00",
    )

    user_repo.create_user("tu-2", "clara", "Clara", TEST_PASSWORD, Role.TOURIST)
    as_other_tourist = login_headers(client, "clara")

    client.post(
        f"/tourist/itineraries/{it_id}/personalization/experiences/{exp_id}",
        headers=as_tourist,
    )

    other_resp = client.get(
        f"/tourist/itineraries/{it_id}/personalization/map/data",
        headers=as_other_tourist,
    )
    assert other_resp.status_code == 200
    assert other_resp.json()["selected_experience_markers"] == []


@pytest.mark.parametrize("headers_fixture", ["as_editor", "as_operator"])
def test_non_tourists_and_anonymous_get_403_on_personalized_map(
    request, client, headers_fixture, api_open_itinerary
):
    it_id = api_open_itinerary["id"]
    headers = request.getfixturevalue(headers_fixture)

    for suffix in ("/map", "/map/data"):
        assert (
            client.get(
                f"/tourist/itineraries/{it_id}/personalization{suffix}",
                headers=headers,
            ).status_code
            == 403
        )
        assert (
            client.get(
                f"/tourist/itineraries/{it_id}/personalization{suffix}"
            ).status_code
            == 403
        )


def test_unknown_itinerary_map_returns_404(client, as_tourist):
    assert (
        client.get(
            "/tourist/itineraries/UNKNOWN/personalization/map/data",
            headers=as_tourist,
        ).status_code
        == 404
    )
    assert (
        client.get(
            "/tourist/itineraries/UNKNOWN/personalization/map",
            headers=as_tourist,
        ).status_code
        == 404
    )
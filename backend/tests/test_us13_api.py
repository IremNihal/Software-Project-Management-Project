"""API integration tests for US13 - Generate a personalized itinerary summary."""

import copy

import pytest

from conftest import TEST_PASSWORD, login_headers
from itinerary_system.models import Role
from test_us07_api import api_open_itinerary, proposal_payload


def _create_approved(
    client, as_editor, as_operator, it_id, payload, segment_id, title, price_type, price
):
    body = {
        **payload,
        "segment_id": segment_id,
        "title": title,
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


def test_ac01_to_ac06_personalized_summary_flow_via_api(
    client, as_editor, as_operator, as_tourist, api_open_itinerary, proposal_payload
):
    it_id = api_open_itinerary["id"]

    # Add a third fixed stop so we test multiple segments (AC02, AC03)
    repo = client.app.state.repo
    itinerary = repo.get(it_id)
    third_stop = copy.deepcopy(itinerary.stops[-1])
    third_stop.id = "s-3"
    third_stop.name = "Spoleto"
    third_stop.description = "Third fixed stop"
    third_stop.latitude = 42.73
    third_stop.longitude = 12.74
    itinerary.stops.append(third_stop)
    repo.save(itinerary)

    seg1 = f"{itinerary.stops[0].id}>{itinerary.stops[1].id}"
    seg2 = f"{itinerary.stops[1].id}>{itinerary.stops[2].id}"

    # AC06: Summary with no optional experiences still shows all fixed stops in order
    empty_resp = client.get(
        f"/tourist/itineraries/{it_id}/personalization/summary",
        headers=as_tourist,
    )
    assert empty_resp.status_code == 200
    empty_data = empty_resp.json()
    assert [s["stop_id"] for s in empty_data["fixed_stops"]] == [
        s.id for s in itinerary.stops
    ]
    assert [s["position"] for s in empty_data["fixed_stops"]] == [1, 2, 3]
    assert empty_data["selected_experiences"] == []
    assert empty_data["selected_count"] == 0
    assert empty_data["total_cost"] == "0.00"
    assert empty_data["total_cost_display"] == "0.00 EUR per person"
    assert empty_data["message"] != ""

    # Create approved experiences across two segments + one unselected experience
    exp_seg1 = _create_approved(
        client, as_editor, as_operator, it_id, proposal_payload,
        seg1, "Wine Tasting", "Paid", "18.50",
    )
    exp_seg2 = _create_approved(
        client, as_editor, as_operator, it_id, proposal_payload,
        seg2, "Olive Mill Tour", "Paid", "11.50",
    )
    unselected_exp = _create_approved(
        client, as_editor, as_operator, it_id, proposal_payload,
        seg1, "Unselected Hot Air Balloon", "Paid", "150.00",
    )

    assert (
        client.post(
            f"/tourist/itineraries/{it_id}/personalization/experiences/{exp_seg1}",
            headers=as_tourist,
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/tourist/itineraries/{it_id}/personalization/experiences/{exp_seg2}",
            headers=as_tourist,
        ).status_code
        == 200
    )

    # AC01-AC05: Open summary and compare with US12 cost and US05 fixed stops
    summary_resp = client.get(
        f"/tourist/itineraries/{it_id}/personalization/summary",
        headers=as_tourist,
    )
    assert summary_resp.status_code == 200
    summary = summary_resp.json()

    cost_resp = client.get(
        f"/tourist/itineraries/{it_id}/personalization/cost",
        headers=as_tourist,
    )
    assert cost_resp.status_code == 200
    cost_data = cost_resp.json()

    public_resp = client.get(f"/catalog/{it_id}")
    assert public_resp.status_code == 200
    public_stops = [s["name"] for s in public_resp.json()["stops"]]

    # AC02: fixed stops match original published itinerary order
    assert [s["name"] for s in summary["fixed_stops"]] == public_stops

    # AC03 & AC04: selected experiences appear with their segment; unselected excluded
    chosen_ids = [e["experience_id"] for e in summary["selected_experiences"]]
    assert chosen_ids == [exp_seg1, exp_seg2]
    assert unselected_exp not in chosen_ids
    assert summary["selected_experiences"][0]["segment_id"] == seg1
    assert summary["selected_experiences"][0]["segment_position"] == 1
    assert summary["selected_experiences"][1]["segment_id"] == seg2
    assert summary["selected_experiences"][1]["segment_position"] == 2
    assert summary["message"] == ""

    # AC05: total cost matches US12
    assert summary["total_cost"] == cost_data["total_cost"] == "30.00"
    assert summary["total_cost_display"] == cost_data["total_cost_display"] == "30.00 EUR per person"
    assert summary["cost_summary"] == cost_data
    assert summary["booking_initiated"] is False
    assert summary["payment_initiated"] is False


def test_summary_isolation_between_tourists_via_api(
    client,
    user_repo,
    as_editor,
    as_operator,
    as_tourist,
    api_open_itinerary,
    proposal_payload,
):
    it_id = api_open_itinerary["id"]
    seg1 = proposal_payload["segment_id"]
    exp_id = _create_approved(
        client, as_editor, as_operator, it_id, proposal_payload,
        seg1, "Cellar Tour", "Paid", "25.00",
    )

    user_repo.create_user("tu-2", "clara", "Clara", TEST_PASSWORD, Role.TOURIST)
    as_other_tourist = login_headers(client, "clara")

    client.post(
        f"/tourist/itineraries/{it_id}/personalization/experiences/{exp_id}",
        headers=as_tourist,
    )

    other_resp = client.get(
        f"/tourist/itineraries/{it_id}/personalization/summary",
        headers=as_other_tourist,
    )
    assert other_resp.status_code == 200
    assert other_resp.json()["selected_experiences"] == []
    assert other_resp.json()["total_cost"] == "0.00"


@pytest.mark.parametrize("headers_fixture", ["as_editor", "as_operator"])
def test_non_tourists_and_anonymous_get_403_on_summary(
    request, client, headers_fixture, api_open_itinerary
):
    it_id = api_open_itinerary["id"]
    headers = request.getfixturevalue(headers_fixture)

    assert (
        client.get(
            f"/tourist/itineraries/{it_id}/personalization/summary",
            headers=headers,
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/tourist/itineraries/{it_id}/personalization/summary"
        ).status_code
        == 403
    )


def test_unknown_itinerary_summary_returns_404(client, as_tourist):
    resp = client.get(
        "/tourist/itineraries/UNKNOWN/personalization/summary",
        headers=as_tourist,
    )
    assert resp.status_code == 404
"""API integration tests for US12 - Calculate the total cost of selected experiences."""

from decimal import Decimal

import pytest

from conftest import TEST_PASSWORD, login_headers
from itinerary_system.models import Role
from test_us07_api import api_open_itinerary, proposal_payload


def _create_approved(
    client, as_editor, as_operator, it_id, payload, title, price_type, price
):
    body = {
        **payload,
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


def test_ac01_to_ac06_total_cost_lifecycle_via_api(
    client, as_editor, as_operator, as_tourist, api_open_itinerary, proposal_payload
):
    it_id = api_open_itinerary["id"]

    paid1 = _create_approved(
        client, as_editor, as_operator, it_id, proposal_payload,
        "Wine Tasting", "Paid", "15.50",
    )
    paid2 = _create_approved(
        client, as_editor, as_operator, it_id, proposal_payload,
        "Olive Mill Tour", "Paid", "24.50",
    )
    free1 = _create_approved(
        client, as_editor, as_operator, it_id, proposal_payload,
        "Free Square Walk", "Free", None,
    )
    # Unselected paid experience must never affect total (AC01)
    _create_approved(
        client, as_editor, as_operator, it_id, proposal_payload,
        "Unselected Balloon Flight", "Paid", "120.00",
    )

    # AC05 & AC06: empty selection -> 0.00 EUR per person
    empty_resp = client.get(
        f"/tourist/itineraries/{it_id}/personalization/cost",
        headers=as_tourist,
    )
    assert empty_resp.status_code == 200
    empty_cost = empty_resp.json()
    assert Decimal(empty_cost["total_cost"]) == Decimal("0.00")
    assert empty_cost["total_cost"] == "0.00"
    assert empty_cost["currency"] == "EUR"
    assert empty_cost["price_unit"] == "per person"
    assert empty_cost["total_cost_display"] == "0.00 EUR per person"
    assert "one person" in empty_cost["cost_scope_note"].lower()
    assert empty_cost["includes_trip_expenses"] is False
    assert empty_cost["booking_initiated"] is False
    assert empty_cost["payment_initiated"] is False

    # AC02: selecting first paid experience increases total (both in US11 and US12 endpoints)
    sel1 = client.post(
        f"/tourist/itineraries/{it_id}/personalization/experiences/{paid1}",
        headers=as_tourist,
    )
    assert sel1.status_code == 200
    assert sel1.json()["cost_summary"]["total_cost"] == "15.50"
    assert sel1.json()["cost_summary"]["total_cost_display"] == "15.50 EUR per person"

    # AC01 & AC02: selecting second paid experience sums only selected paid experiences
    sel2 = client.post(
        f"/tourist/itineraries/{it_id}/personalization/experiences/{paid2}",
        headers=as_tourist,
    )
    assert sel2.status_code == 200
    assert sel2.json()["cost_summary"]["total_cost"] == "40.00"

    # AC04: selecting a free experience keeps total unchanged
    sel_free = client.post(
        f"/tourist/itineraries/{it_id}/personalization/experiences/{free1}",
        headers=as_tourist,
    )
    assert sel_free.status_code == 200
    cost_with_free = sel_free.json()["cost_summary"]
    assert cost_with_free["total_cost"] == "40.00"
    assert cost_with_free["selected_count"] == 3
    assert cost_with_free["paid_count"] == 2
    assert cost_with_free["free_count"] == 1

    # Dedicated US12 endpoint matches
    cost_resp = client.get(
        f"/tourist/itineraries/{it_id}/personalization/cost",
        headers=as_tourist,
    )
    assert cost_resp.status_code == 200
    assert cost_resp.json()["total_cost"] == "40.00"
    assert cost_resp.json()["total_cost_display"] == "40.00 EUR per person"

    # AC03: deselecting first paid experience decreases total by 15.50
    desel1 = client.delete(
        f"/tourist/itineraries/{it_id}/personalization/experiences/{paid1}",
        headers=as_tourist,
    )
    assert desel1.status_code == 200
    assert desel1.json()["cost_summary"]["total_cost"] == "24.50"

    # AC05: deselecting remaining experiences returns total to 0.00
    client.delete(
        f"/tourist/itineraries/{it_id}/personalization/experiences/{paid2}",
        headers=as_tourist,
    )
    client.delete(
        f"/tourist/itineraries/{it_id}/personalization/experiences/{free1}",
        headers=as_tourist,
    )
    final_resp = client.get(
        f"/tourist/itineraries/{it_id}/personalization/cost",
        headers=as_tourist,
    )
    assert final_resp.status_code == 200
    assert final_resp.json()["total_cost"] == "0.00"
    assert final_resp.json()["total_cost_display"] == "0.00 EUR per person"


def test_cost_isolation_between_tourists_via_api(
    client,
    user_repo,
    as_editor,
    as_operator,
    as_tourist,
    api_open_itinerary,
    proposal_payload,
):
    it_id = api_open_itinerary["id"]
    paid = _create_approved(
        client, as_editor, as_operator, it_id, proposal_payload,
        "Truffle Hunt", "Paid", "50.00",
    )

    user_repo.create_user("tu-2", "clara", "Clara", TEST_PASSWORD, Role.TOURIST)
    as_other_tourist = login_headers(client, "clara")

    client.post(
        f"/tourist/itineraries/{it_id}/personalization/experiences/{paid}",
        headers=as_tourist,
    )

    other_cost = client.get(
        f"/tourist/itineraries/{it_id}/personalization/cost",
        headers=as_other_tourist,
    )
    assert other_cost.status_code == 200
    assert other_cost.json()["total_cost"] == "0.00"


@pytest.mark.parametrize("headers_fixture", ["as_editor", "as_operator"])
def test_non_tourists_and_anonymous_get_403_on_cost(
    request, client, headers_fixture, api_open_itinerary
):
    it_id = api_open_itinerary["id"]
    headers = request.getfixturevalue(headers_fixture)

    assert (
        client.get(
            f"/tourist/itineraries/{it_id}/personalization/cost",
            headers=headers,
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/tourist/itineraries/{it_id}/personalization/cost"
        ).status_code
        == 403
    )


def test_unknown_itinerary_cost_returns_404(client, as_tourist):
    resp = client.get(
        "/tourist/itineraries/UNKNOWN/personalization/cost",
        headers=as_tourist,
    )
    assert resp.status_code == 404
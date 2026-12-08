"""US08 - Experience pricing API integration tests."""

from decimal import Decimal

import pytest

from test_us07_api import (
    api_open_itinerary,
    proposal_payload,
)


# AC01 / AC02 - Free experience without a price.
def test_free_without_price(
    client, as_operator, api_open_itinerary, proposal_payload
):
    itinerary_id = api_open_itinerary["id"]

    proposal_payload["price_type"] = "Free"
    proposal_payload.pop("price")

    response = client.post(
        f"/operator/itineraries/{itinerary_id}/proposals",
        headers=as_operator,
        json=proposal_payload,
    )

    assert response.status_code == 201

    proposal = response.json()

    assert proposal["price_type"] == "Free"
    assert Decimal(proposal["price"]) == Decimal("0.00")
    assert proposal["currency"] == "EUR"
    assert proposal["price_unit"] == "per person"


# AC02 - Free experience with explicit zero price.
def test_free_with_zero_price(
    client, as_operator, api_open_itinerary, proposal_payload
):
    itinerary_id = api_open_itinerary["id"]

    proposal_payload["price_type"] = "Free"
    proposal_payload["price"] = "0.00"

    response = client.post(
        f"/operator/itineraries/{itinerary_id}/proposals",
        headers=as_operator,
        json=proposal_payload,
    )

    assert response.status_code == 201
    assert Decimal(response.json()["price"]) == Decimal("0.00")


# AC02 - Reject inconsistent free pricing.
@pytest.mark.parametrize("price", ["10.00", "-5.00"])
def test_free_with_nonzero_price(
    client, as_operator, api_open_itinerary,
    proposal_payload, price
):
    itinerary_id = api_open_itinerary["id"]

    proposal_payload["price_type"] = "Free"
    proposal_payload["price"] = price

    response = client.post(
        f"/operator/itineraries/{itinerary_id}/proposals",
        headers=as_operator,
        json=proposal_payload,
    )

    assert response.status_code == 422
    assert client.app.state.repo.count_proposals() == 0


# AC01 / AC03 - Valid paid price and monetary information.
@pytest.mark.parametrize("price", ["0.01", "15.50", "100.00"])
def test_valid_paid_price(
    client, as_operator, api_open_itinerary,
    proposal_payload, price
):
    itinerary_id = api_open_itinerary["id"]

    proposal_payload["price_type"] = "Paid"
    proposal_payload["price"] = price

    response = client.post(
        f"/operator/itineraries/{itinerary_id}/proposals",
        headers=as_operator,
        json=proposal_payload,
    )

    assert response.status_code == 201

    proposal = response.json()

    assert proposal["price_type"] == "Paid"
    assert Decimal(proposal["price"]) == Decimal(price)
    assert proposal["currency"] == "EUR"
    assert proposal["price_unit"] == "per person"


# AC03 / AC04 - Reject invalid paid prices.
@pytest.mark.parametrize(
    "price",
    [
        "0",
        "-10",
        None,
        "invalid",
        "NaN",
        "Infinity",
        "-Infinity",
    ],
)
def test_invalid_paid_price(
    client, as_operator, api_open_itinerary,
    proposal_payload, price
):
    itinerary_id = api_open_itinerary["id"]

    proposal_payload["price_type"] = "Paid"
    proposal_payload["price"] = price

    response = client.post(
        f"/operator/itineraries/{itinerary_id}/proposals",
        headers=as_operator,
        json=proposal_payload,
    )

    assert response.status_code == 422
    assert client.app.state.repo.count_proposals() == 0


# AC04 - Missing paid price.
def test_paid_without_price(
    client, as_operator, api_open_itinerary, proposal_payload
):
    itinerary_id = api_open_itinerary["id"]

    proposal_payload["price_type"] = "Paid"
    proposal_payload.pop("price")

    response = client.post(
        f"/operator/itineraries/{itinerary_id}/proposals",
        headers=as_operator,
        json=proposal_payload,
    )

    assert response.status_code == 422
    assert client.app.state.repo.count_proposals() == 0


# AC01 - Invalid price type.
def test_invalid_price_type(
    client, as_operator, api_open_itinerary, proposal_payload
):
    itinerary_id = api_open_itinerary["id"]

    proposal_payload["price_type"] = "invalid"

    response = client.post(
        f"/operator/itineraries/{itinerary_id}/proposals",
        headers=as_operator,
        json=proposal_payload,
    )

    assert response.status_code == 422
    assert client.app.state.repo.count_proposals() == 0
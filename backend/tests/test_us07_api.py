import pytest
from decimal import Decimal


@pytest.fixture
def api_open_itinerary(client, as_editor, api_draft):
    itinerary_id = api_draft["id"]
    base = f"/editor/itineraries/{itinerary_id}"

    for name, latitude, longitude in [
        ("Stop A", 43.1, 13.1),
        ("Stop B", 43.2, 13.2),
    ]:
        response = client.post(
            f"{base}/stops",
            headers=as_editor,
            json={
                "name": name,
                "description": "Test stop",
                "latitude": latitude,
                "longitude": longitude,
            },
        )
        assert response.status_code == 201

    response = client.post(
        f"{base}/publish",
        headers=as_editor,
    )
    assert response.status_code == 200

    response = client.patch(
        f"{base}/participation",
        headers=as_editor,
        json={"participation": "Open"},
    )
    assert response.status_code == 200

    return response.json()


@pytest.fixture
def proposal_payload(client, as_operator, api_open_itinerary):
    itinerary_id = api_open_itinerary["id"]

    response = client.get(
        f"/operator/itineraries/{itinerary_id}/segments",
        headers=as_operator,
    )
    assert response.status_code == 200

    return {
        "segment_id": response.json()[0]["id"],
        "title": "Guided cultural tour",
        "description": "A guided historical visit.",
        "latitude": 43.15,
        "longitude": 13.15,
        "price_type": "Paid",
        "price": "15.00",
    }


def test_list_open_itineraries(
    client, as_operator, api_open_itinerary
):
    response = client.get(
        "/operator/itineraries",
        headers=as_operator,
    )

    assert response.status_code == 200
    assert any(
        item["id"] == api_open_itinerary["id"]
        for item in response.json()
    )


def test_list_available_segments(
    client, as_operator, api_open_itinerary
):
    itinerary_id = api_open_itinerary["id"]

    response = client.get(
        f"/operator/itineraries/{itinerary_id}/segments",
        headers=as_operator,
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_submit_valid_proposal(
    client, as_operator, api_open_itinerary, proposal_payload
):
    itinerary_id = api_open_itinerary["id"]

    response = client.post(
        f"/operator/itineraries/{itinerary_id}/proposals",
        headers=as_operator,
        json=proposal_payload,
    )

    assert response.status_code == 201

    proposal = response.json()

    assert proposal["status"] == "Pending approval"
    assert proposal["operator_id"] == "op-1"
    assert proposal["itinerary_id"] == itinerary_id
    assert proposal["segment_id"] == proposal_payload["segment_id"]
    assert Decimal(proposal["price"]) == Decimal("15.00")


def test_closed_itinerary_rejects_proposal(
    client, as_editor, as_operator,
    api_open_itinerary, proposal_payload
):
    itinerary_id = api_open_itinerary["id"]

    response = client.patch(
        f"/editor/itineraries/{itinerary_id}/participation",
        headers=as_editor,
        json={"participation": "Closed"},
    )
    assert response.status_code == 200

    response = client.post(
        f"/operator/itineraries/{itinerary_id}/proposals",
        headers=as_operator,
        json=proposal_payload,
    )

    assert response.status_code == 409


def test_closed_itinerary_excluded_from_list(
    client, as_editor, as_operator, api_open_itinerary
):
    itinerary_id = api_open_itinerary["id"]

    response = client.patch(
        f"/editor/itineraries/{itinerary_id}/participation",
        headers=as_editor,
        json={"participation": "Closed"},
    )
    assert response.status_code == 200

    response = client.get(
        "/operator/itineraries",
        headers=as_operator,
    )

    assert response.status_code == 200
    assert all(
        item["id"] != itinerary_id
        for item in response.json()
    )


@pytest.mark.parametrize(
    "headers_fixture",
    ["as_editor", "as_tourist"],
)
def test_unauthorized_role(
    client, request, api_open_itinerary,
    proposal_payload, headers_fixture
):
    headers = request.getfixturevalue(headers_fixture)
    itinerary_id = api_open_itinerary["id"]

    response = client.post(
        f"/operator/itineraries/{itinerary_id}/proposals",
        headers=headers,
        json=proposal_payload,
    )

    assert response.status_code == 403


def test_anonymous_proposal(
    client, api_open_itinerary, proposal_payload
):
    itinerary_id = api_open_itinerary["id"]

    response = client.post(
        f"/operator/itineraries/{itinerary_id}/proposals",
        json=proposal_payload,
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "field",
    [
        "title",
        "description",
        "segment_id",
        "latitude",
        "longitude",
        "price_type",
        "price",
    ],
)
def test_missing_mandatory_field(
    client, as_operator, api_open_itinerary,
    proposal_payload, field
):
    itinerary_id = api_open_itinerary["id"]
    proposal_payload.pop(field)

    response = client.post(
        f"/operator/itineraries/{itinerary_id}/proposals",
        headers=as_operator,
        json=proposal_payload,
    )

    assert response.status_code == 422


def test_invalid_segment(
    client, as_operator, api_open_itinerary, proposal_payload
):
    itinerary_id = api_open_itinerary["id"]
    proposal_payload["segment_id"] = "invalid-segment"

    response = client.post(
        f"/operator/itineraries/{itinerary_id}/proposals",
        headers=as_operator,
        json=proposal_payload,
    )

    assert response.status_code == 422


def test_invalid_price(
    client, as_operator, api_open_itinerary, proposal_payload
):
    itinerary_id = api_open_itinerary["id"]
    proposal_payload["price"] = "-10"

    response = client.post(
        f"/operator/itineraries/{itinerary_id}/proposals",
        headers=as_operator,
        json=proposal_payload,
    )

    assert response.status_code == 422
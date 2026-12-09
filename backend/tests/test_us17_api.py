"""API integration tests for US17 - View available optional experiences."""

from test_us07_api import api_open_itinerary, proposal_payload


def test_ac01_ac02_ac04_public_views_without_authentication(
    client, as_editor, as_operator, api_open_itinerary, proposal_payload
):
    it_id = api_open_itinerary["id"]

    paid_resp = client.post(
        f"/operator/itineraries/{it_id}/proposals",
        json={
            **proposal_payload,
            "title": "Wine Tasting",
            "price_type": "Paid",
            "price": "25.00",
        },
        headers=as_operator,
    )
    assert paid_resp.status_code == 201
    paid_id = paid_resp.json()["id"]

    free_resp = client.post(
        f"/operator/itineraries/{it_id}/proposals",
        json={
            **proposal_payload,
            "title": "Free Walking Tour",
            "price_type": "Free",
            "price": None,
        },
        headers=as_operator,
    )
    assert free_resp.status_code == 201
    free_id = free_resp.json()["id"]

    assert (
        client.post(
            f"/editor/itineraries/{it_id}/proposals/{paid_id}/approve",
            headers=as_editor,
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/editor/itineraries/{it_id}/proposals/{free_id}/approve",
            headers=as_editor,
        ).status_code
        == 200
    )

    # Dedicated US17 endpoint without authentication
    response = client.get(f"/catalog/{it_id}/experiences")
    assert response.status_code == 200
    data = response.json()

    assert len(data["fixed_stops"]) == 2
    assert all(s["item_type"] == "fixed_stop" for s in data["fixed_stops"])

    seg = data["segments"][0]
    assert seg["message"] == ""
    assert len(seg["experiences"]) == 2
    assert all(
        e["item_type"] == "optional_experience" for e in seg["experiences"]
    )
    assert seg["experiences"][0]["title"] == "Wine Tasting"
    assert seg["experiences"][0]["operator_id"] == "op-1"
    assert seg["experiences"][0]["price_display"] == "25.00 EUR per person"
    assert seg["experiences"][1]["title"] == "Free Walking Tour"
    assert seg["experiences"][1]["price_display"] == "Free"

    # Public itinerary detail page (US05 extended) also includes them
    detail_resp = client.get(f"/catalog/{it_id}")
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert len(detail["experiences_by_segment"][0]["experiences"]) == 2


def test_ac03_ac05_unapproved_excluded_and_empty_segment_message(
    client, as_editor, as_operator, api_open_itinerary, proposal_payload
):
    it_id = api_open_itinerary["id"]

    client.post(
        f"/operator/itineraries/{it_id}/proposals",
        json={**proposal_payload, "title": "Pending Tour"},
        headers=as_operator,
    )
    rejected = client.post(
        f"/operator/itineraries/{it_id}/proposals",
        json={**proposal_payload, "title": "Rejected Tour"},
        headers=as_operator,
    ).json()
    client.post(
        f"/editor/itineraries/{it_id}/proposals/{rejected['id']}/reject",
        json={"reason": "Not aligned"},
        headers=as_editor,
    )

    response = client.get(f"/catalog/{it_id}/experiences")
    assert response.status_code == 200
    seg = response.json()["segments"][0]
    assert seg["experiences"] == []
    assert seg["message"] != ""


def test_draft_and_unknown_itinerary_return_404(client, as_editor):
    draft_resp = client.post(
        "/editor/itineraries",
        json={
            "title": "Hidden Draft",
            "theme": "History",
            "description": "Not published yet",
            "geographic_area": "Perugia",
        },
        headers=as_editor,
    )
    assert draft_resp.status_code == 201
    draft_id = draft_resp.json()["id"]

    assert client.get(f"/catalog/{draft_id}/experiences").status_code == 404
    assert client.get("/catalog/UNKNOWN/experiences").status_code == 404
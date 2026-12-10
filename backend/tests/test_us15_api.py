"""API integration tests for US15 - Approve or reject experience proposals."""

import pytest

from test_us07_api import api_open_itinerary, proposal_payload


@pytest.fixture
def api_pending_proposal(
    client, as_operator, api_open_itinerary, proposal_payload
):
    itinerary_id = api_open_itinerary["id"]
    response = client.post(
        f"/operator/itineraries/{itinerary_id}/proposals",
        json=proposal_payload,
        headers=as_operator,
    )
    assert response.status_code == 201
    return response.json()


def test_ac01_ac02_ac05_approve_proposal_via_api(
    client, as_editor, api_pending_proposal
):
    itinerary_id = api_pending_proposal["itinerary_id"]
    proposal_id = api_pending_proposal["id"]

    response = client.post(
        f"/editor/itineraries/{itinerary_id}/proposals/{proposal_id}/approve",
        headers=as_editor,
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "Approved"
    assert data["decided_by"] == "ed-1"
    assert data["decided_at"] is not None
    assert data["rejection_reason"] is None


def test_ac03_ac04_ac05_reject_proposal_via_api(
    client, as_editor, api_pending_proposal
):
    itinerary_id = api_pending_proposal["itinerary_id"]
    proposal_id = api_pending_proposal["id"]

    response = client.post(
        f"/editor/itineraries/{itinerary_id}/proposals/{proposal_id}/reject",
        headers=as_editor,
        json={"reason": "Outside the geographic scope"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "Rejected"
    assert data["rejection_reason"] == "Outside the geographic scope"
    assert data["decided_by"] == "ed-1"
    assert data["decided_at"] is not None


def test_ac03_reject_with_blank_reason_returns_422(
    client, as_editor, api_pending_proposal
):
    itinerary_id = api_pending_proposal["itinerary_id"]
    proposal_id = api_pending_proposal["id"]

    response = client.post(
        f"/editor/itineraries/{itinerary_id}/proposals/{proposal_id}/reject",
        headers=as_editor,
        json={"reason": "   "},
    )

    assert response.status_code == 422


def test_ac06_repeat_decision_returns_409(
    client, as_editor, api_pending_proposal
):
    itinerary_id = api_pending_proposal["itinerary_id"]
    proposal_id = api_pending_proposal["id"]

    first = client.post(
        f"/editor/itineraries/{itinerary_id}/proposals/{proposal_id}/approve",
        headers=as_editor,
    )
    assert first.status_code == 200

    second = client.post(
        f"/editor/itineraries/{itinerary_id}/proposals/{proposal_id}/approve",
        headers=as_editor,
    )
    assert second.status_code == 409

    third = client.post(
        f"/editor/itineraries/{itinerary_id}/proposals/{proposal_id}/reject",
        headers=as_editor,
        json={"reason": "Changed mind"},
    )
    assert third.status_code == 409


@pytest.mark.parametrize(
    "headers_fixture",
    ["as_other_editor", "as_operator", "as_tourist"],
)
def test_unauthorized_roles_get_403(
    client, request, headers_fixture, api_pending_proposal
):
    headers = request.getfixturevalue(headers_fixture)
    itinerary_id = api_pending_proposal["itinerary_id"]
    proposal_id = api_pending_proposal["id"]

    response = client.post(
        f"/editor/itineraries/{itinerary_id}/proposals/{proposal_id}/approve",
        headers=headers,
    )
    assert response.status_code == 403


def test_anonymous_user_gets_403(client, api_pending_proposal):
    itinerary_id = api_pending_proposal["itinerary_id"]
    proposal_id = api_pending_proposal["id"]

    response = client.post(
        f"/editor/itineraries/{itinerary_id}/proposals/{proposal_id}/approve"
    )
    assert response.status_code == 403


def test_unknown_proposal_gets_404(client, as_editor, api_open_itinerary):
    itinerary_id = api_open_itinerary["id"]

    response = client.post(
        f"/editor/itineraries/{itinerary_id}/proposals/UNKNOWN/approve",
        headers=as_editor,
    )
    assert response.status_code == 404
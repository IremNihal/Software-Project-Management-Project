"""API integration tests for US14 - Review experience proposals."""

from decimal import Decimal

import pytest

from itinerary_system.models import ProposalStatus

from test_us07_api import (
    api_open_itinerary,
    proposal_payload,
)


@pytest.fixture
def api_submitted_proposal(
    client,
    as_operator,
    api_open_itinerary,
    proposal_payload,
):
    itinerary_id = api_open_itinerary["id"]

    response = client.post(
        f"/operator/itineraries/{itinerary_id}/proposals",
        json=proposal_payload,
        headers=as_operator,
    )

    assert response.status_code == 201
    return response.json()


# AC01 - List pending proposals


def test_editor_can_list_proposals(
    client, as_editor, api_submitted_proposal
):
    itinerary_id = api_submitted_proposal["itinerary_id"]

    response = client.get(
        f"/editor/itineraries/{itinerary_id}/proposals",
        headers=as_editor,
        params={"status": "Pending approval"},
    )

    assert response.status_code == 200
    proposals = response.json()

    assert len(proposals) == 1
    assert proposals[0]["id"] == api_submitted_proposal["id"]
    assert proposals[0]["status"] == "Pending approval"


def test_empty_proposal_list(
    client, as_editor, api_open_itinerary
):
    itinerary_id = api_open_itinerary["id"]

    response = client.get(
        f"/editor/itineraries/{itinerary_id}/proposals",
        headers=as_editor,
    )

    assert response.status_code == 200
    assert response.json() == []


# AC02 - Complete proposal information


def test_complete_proposal_details(
    client, as_editor, api_submitted_proposal
):
    itinerary_id = api_submitted_proposal["itinerary_id"]
    proposal_id = api_submitted_proposal["id"]

    response = client.get(
        f"/editor/itineraries/{itinerary_id}/proposals/{proposal_id}",
        headers=as_editor,
    )

    assert response.status_code == 200
    data = response.json()

    assert data["id"] == proposal_id
    assert data["operator_id"] == api_submitted_proposal["operator_id"]
    assert data["operator_name"] == "Operator"
    assert data["title"] == api_submitted_proposal["title"]
    assert data["description"] == api_submitted_proposal["description"]
    assert data["latitude"] == api_submitted_proposal["latitude"]
    assert data["longitude"] == api_submitted_proposal["longitude"]

    assert data["segment"]["id"] == data["segment_id"]
    assert data["segment"]["from_stop_name"]
    assert data["segment"]["to_stop_name"]

    assert data["price_type"] == "Paid"
    assert Decimal(data["price"]) == Decimal("15.00")
    assert data["currency"] == "EUR"
    assert data["price_unit"] == "per person"
    assert data["status"] == "Pending approval"


# AC03 - Read-only review


def test_review_does_not_change_proposal(
    client, as_editor, api_submitted_proposal
):
    itinerary_id = api_submitted_proposal["itinerary_id"]
    proposal_id = api_submitted_proposal["id"]

    repo = client.app.state.repo
    before = repo.get_proposal(proposal_id)

    response = client.get(
        f"/editor/itineraries/{itinerary_id}/proposals/{proposal_id}",
        headers=as_editor,
    )

    assert response.status_code == 200

    after = repo.get_proposal(proposal_id)

    assert before == after
    assert after.status is ProposalStatus.PENDING


# AC04 - Access control


@pytest.mark.parametrize(
    "headers_fixture",
    ["as_other_editor", "as_operator", "as_tourist"],
)
def test_unauthorized_users_cannot_list(
    client,
    request,
    headers_fixture,
    api_submitted_proposal,
):
    headers = request.getfixturevalue(headers_fixture)
    itinerary_id = api_submitted_proposal["itinerary_id"]

    response = client.get(
        f"/editor/itineraries/{itinerary_id}/proposals",
        headers=headers,
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "headers_fixture",
    ["as_other_editor", "as_operator", "as_tourist"],
)
def test_unauthorized_users_cannot_open(
    client,
    request,
    headers_fixture,
    api_submitted_proposal,
):
    headers = request.getfixturevalue(headers_fixture)
    itinerary_id = api_submitted_proposal["itinerary_id"]
    proposal_id = api_submitted_proposal["id"]

    response = client.get(
        f"/editor/itineraries/{itinerary_id}/proposals/{proposal_id}",
        headers=headers,
    )

    assert response.status_code == 403


def test_anonymous_user_cannot_list(
    client, api_submitted_proposal
):
    itinerary_id = api_submitted_proposal["itinerary_id"]

    response = client.get(
        f"/editor/itineraries/{itinerary_id}/proposals"
    )

    assert response.status_code == 403


def test_anonymous_user_cannot_open(
    client, api_submitted_proposal
):
    itinerary_id = api_submitted_proposal["itinerary_id"]
    proposal_id = api_submitted_proposal["id"]

    response = client.get(
        f"/editor/itineraries/{itinerary_id}/proposals/{proposal_id}"
    )

    assert response.status_code == 403


def test_unknown_itinerary(client, as_editor):
    response = client.get(
        "/editor/itineraries/UNKNOWN/proposals",
        headers=as_editor,
    )

    assert response.status_code == 404


def test_unknown_proposal(
    client, as_editor, api_open_itinerary
):
    itinerary_id = api_open_itinerary["id"]

    response = client.get(
        f"/editor/itineraries/{itinerary_id}/proposals/UNKNOWN",
        headers=as_editor,
    )

    assert response.status_code == 404


def test_proposal_from_different_itinerary(
    client, as_editor, api_submitted_proposal
):
    itinerary_id = api_submitted_proposal["itinerary_id"]
    proposal_id = api_submitted_proposal["id"]

    repo = client.app.state.repo
    proposal = repo.get_proposal(proposal_id)

    proposal.itinerary_id = "OTHER-ITINERARY"
    repo.save_proposal(proposal)

    response = client.get(
        f"/editor/itineraries/{itinerary_id}/proposals/{proposal_id}",
        headers=as_editor,
    )

    assert response.status_code == 404


# AC05 - Distinguish proposal statuses


@pytest.mark.parametrize(
    "status",
    [
        ProposalStatus.PENDING,
        ProposalStatus.APPROVED,
        ProposalStatus.REJECTED,
    ],
)
def test_filter_proposals_by_status(
    client, as_editor, api_submitted_proposal, status
):
    itinerary_id = api_submitted_proposal["itinerary_id"]
    proposal_id = api_submitted_proposal["id"]

    repo = client.app.state.repo
    proposal = repo.get_proposal(proposal_id)

    proposal.status = status
    repo.save_proposal(proposal)

    response = client.get(
        f"/editor/itineraries/{itinerary_id}/proposals",
        headers=as_editor,
        params={"status": status.value},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["status"] == status.value


def test_filter_excludes_other_statuses(
    client, as_editor, api_submitted_proposal
):
    itinerary_id = api_submitted_proposal["itinerary_id"]
    proposal_id = api_submitted_proposal["id"]

    repo = client.app.state.repo
    proposal = repo.get_proposal(proposal_id)

    proposal.status = ProposalStatus.APPROVED
    repo.save_proposal(proposal)

    response = client.get(
        f"/editor/itineraries/{itinerary_id}/proposals",
        headers=as_editor,
        params={"status": "Pending approval"},
    )

    assert response.status_code == 200
    assert response.json() == []


def test_invalid_status_filter(
    client, as_editor, api_open_itinerary
):
    itinerary_id = api_open_itinerary["id"]

    response = client.get(
        f"/editor/itineraries/{itinerary_id}/proposals",
        headers=as_editor,
        params={"status": "Invalid"},
    )

    assert response.status_code == 422
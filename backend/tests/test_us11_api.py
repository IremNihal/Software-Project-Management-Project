"""API integration tests for US11 - Select and deselect optional experiences."""

import copy

import pytest

from conftest import TEST_PASSWORD, login_headers
from itinerary_system.models import ProposalStatus, Role
from test_us07_api import api_open_itinerary, proposal_payload


def _create_approved(client, as_editor, as_operator, it_id, payload, title="Wine Tasting"):
    created = client.post(
        f"/operator/itineraries/{it_id}/proposals",
        json={**payload, "title": title},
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


def test_ac01_to_ac05_select_and_deselect_flow_via_api(
    client, as_editor, as_operator, as_tourist, api_open_itinerary, proposal_payload
):
    it_id = api_open_itinerary["id"]
    exp1_id = _create_approved(
        client, as_editor, as_operator, it_id, proposal_payload, "Wine Tasting"
    )
    exp2_id = _create_approved(
        client, as_editor, as_operator, it_id, proposal_payload, "Olive Mill Tour"
    )

    # Initial personalization is empty and preserves fixed stops
    init_resp = client.get(
        f"/tourist/itineraries/{it_id}/personalization",
        headers=as_tourist,
    )
    assert init_resp.status_code == 200
    init_data = init_resp.json()
    assert init_data["selected_experience_ids"] == []
    assert len(init_data["fixed_stops"]) == 2
    original_stops = init_data["fixed_stops"]

    # Select first experience (AC01, AC02, AC05)
    sel1 = client.post(
        f"/tourist/itineraries/{it_id}/personalization/experiences/{exp1_id}",
        headers=as_tourist,
    )
    assert sel1.status_code == 200
    d1 = sel1.json()
    assert d1["selected_experience_ids"] == [exp1_id]
    assert d1["selected_count"] == 1
    assert d1["booking_initiated"] is False
    assert d1["payment_initiated"] is False
    assert d1["fixed_stops"] == original_stops

    by_id = {e["id"]: e for e in d1["segments"][0]["experiences"]}
    assert by_id[exp1_id]["is_selected"] is True
    assert by_id[exp1_id]["can_deselect"] is True
    assert by_id[exp2_id]["is_selected"] is False

    # Selecting the same experience again returns 409
    dup = client.post(
        f"/tourist/itineraries/{it_id}/personalization/experiences/{exp1_id}",
        headers=as_tourist,
    )
    assert dup.status_code == 409

    # Select second experience on the same segment
    sel2 = client.post(
        f"/tourist/itineraries/{it_id}/personalization/experiences/{exp2_id}",
        headers=as_tourist,
    )
    assert sel2.status_code == 200
    assert sel2.json()["selected_experience_ids"] == [exp1_id, exp2_id]

    # Deselect first experience (AC03, AC04)
    desel = client.delete(
        f"/tourist/itineraries/{it_id}/personalization/experiences/{exp1_id}",
        headers=as_tourist,
    )
    assert desel.status_code == 200
    d3 = desel.json()
    assert d3["selected_experience_ids"] == [exp2_id]
    assert d3["selected_count"] == 1
    assert d3["fixed_stops"] == original_stops

    # Deselecting again returns 409
    desel_again = client.delete(
        f"/tourist/itineraries/{it_id}/personalization/experiences/{exp1_id}",
        headers=as_tourist,
    )
    assert desel_again.status_code == 409


def test_ac01_ineligible_experiences_rejected_via_api(
    client, as_editor, as_operator, as_tourist, api_open_itinerary, proposal_payload
):
    it_id = api_open_itinerary["id"]

    # Pending experience -> 409
    pending = client.post(
        f"/operator/itineraries/{it_id}/proposals",
        json={**proposal_payload, "title": "Pending Tour"},
        headers=as_operator,
    ).json()
    assert (
        client.post(
            f"/tourist/itineraries/{it_id}/personalization/experiences/{pending['id']}",
            headers=as_tourist,
        ).status_code
        == 409
    )

    # Rejected experience -> 409
    rejected = client.post(
        f"/operator/itineraries/{it_id}/proposals",
        json={**proposal_payload, "title": "Rejected Tour"},
        headers=as_operator,
    ).json()
    client.post(
        f"/editor/itineraries/{it_id}/proposals/{rejected['id']}/reject",
        json={"reason": "Not suitable"},
        headers=as_editor,
    )
    assert (
        client.post(
            f"/tourist/itineraries/{it_id}/personalization/experiences/{rejected['id']}",
            headers=as_tourist,
        ).status_code
        == 409
    )

    # Withdrawn experience -> 409
    withdrawn_id = _create_approved(
        client, as_editor, as_operator, it_id, proposal_payload, "Withdrawn Tour"
    )
    repo = client.app.state.repo
    w_prop = repo.get_proposal(withdrawn_id)
    w_prop.status = ProposalStatus.WITHDRAWN
    repo.save_proposal(w_prop)
    assert (
        client.post(
            f"/tourist/itineraries/{it_id}/personalization/experiences/{withdrawn_id}",
            headers=as_tourist,
        ).status_code
        == 409
    )

    # Approved experience belonging to another itinerary -> 404
    other_it = copy.deepcopy(repo.get(it_id))
    other_it.id = "ITN-OTHER"
    repo.save(other_it)
    other_exp_id = _create_approved(
        client, as_editor, as_operator, "ITN-OTHER", proposal_payload, "Other Tour"
    )
    assert (
        client.post(
            f"/tourist/itineraries/{it_id}/personalization/experiences/{other_exp_id}",
            headers=as_tourist,
        ).status_code
        == 404
    )


def test_tourist_isolation_via_api(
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
        client, as_editor, as_operator, it_id, proposal_payload
    )

    user_repo.create_user("tu-2", "clara", "Clara", TEST_PASSWORD, Role.TOURIST)
    as_other_tourist = login_headers(client, "clara")

    assert (
        client.post(
            f"/tourist/itineraries/{it_id}/personalization/experiences/{exp_id}",
            headers=as_tourist,
        ).status_code
        == 200
    )

    other_resp = client.get(
        f"/tourist/itineraries/{it_id}/personalization",
        headers=as_other_tourist,
    )
    assert other_resp.status_code == 200
    assert other_resp.json()["selected_experience_ids"] == []


@pytest.mark.parametrize("headers_fixture", ["as_editor", "as_operator"])
def test_non_tourists_and_anonymous_get_403(
    request, client, headers_fixture, api_open_itinerary
):
    it_id = api_open_itinerary["id"]
    headers = request.getfixturevalue(headers_fixture)

    assert (
        client.get(
            f"/tourist/itineraries/{it_id}/personalization",
            headers=headers,
        ).status_code
        == 403
    )
    assert (
        client.get(f"/tourist/itineraries/{it_id}/personalization").status_code
        == 403
    )
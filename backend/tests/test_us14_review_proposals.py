"""Business logic tests for US14 - Review experience proposals."""

import pytest

from itinerary_system.errors import (
    NotFoundError,
    PermissionDeniedError,
)
from itinerary_system.models import ProposalStatus
from itinerary_system.us07_propose_experience import propose_experience
from itinerary_system.us14_review_proposals import (
    list_proposals,
    get_proposal_details,
)

from test_us07_propose_experience import (
    operator,
    open_itinerary,
    proposal_data,
)


@pytest.fixture
def submitted_proposal(
    operator, repo, proposal_data
):
    return propose_experience(
        operator,
        repo,
        **proposal_data,
    )


# AC01 - List proposals


def test_editor_can_list_pending_proposals(
    editor, repo, open_itinerary, submitted_proposal
):
    proposals = list_proposals(
        editor,
        repo,
        open_itinerary.id,
        ProposalStatus.PENDING,
    )

    assert len(proposals) == 1
    assert proposals[0].id == submitted_proposal.id
    assert proposals[0].status is ProposalStatus.PENDING


def test_empty_proposal_list(
    editor, repo, open_itinerary
):
    assert list_proposals(
        editor, repo, open_itinerary.id
    ) == []


# AC02 - Complete proposal information


def test_complete_proposal_information(
    editor, repo, open_itinerary, submitted_proposal
):
    proposal = get_proposal_details(
        editor,
        repo,
        open_itinerary.id,
        submitted_proposal.id,
    )

    assert proposal == submitted_proposal
    assert proposal.operator_id == submitted_proposal.operator_id
    assert proposal.description == submitted_proposal.description
    assert proposal.latitude == submitted_proposal.latitude
    assert proposal.longitude == submitted_proposal.longitude
    assert proposal.segment_id == submitted_proposal.segment_id
    assert proposal.price_type == submitted_proposal.price_type
    assert proposal.price == submitted_proposal.price


# AC03 - Read-only review


def test_review_does_not_change_proposal(
    editor, repo, open_itinerary, submitted_proposal
):
    before = repo.get_proposal(submitted_proposal.id)

    list_proposals(
        editor, repo, open_itinerary.id
    )

    get_proposal_details(
        editor,
        repo,
        open_itinerary.id,
        submitted_proposal.id,
    )

    after = repo.get_proposal(submitted_proposal.id)

    assert before == after
    assert after.status is ProposalStatus.PENDING


# AC04 - Access control


def test_other_editor_cannot_list_proposals(
    other_editor, repo, open_itinerary, submitted_proposal
):
    with pytest.raises(PermissionDeniedError):
        list_proposals(
            other_editor, repo, open_itinerary.id
        )


def test_other_editor_cannot_open_proposal(
    other_editor, repo, open_itinerary, submitted_proposal
):
    with pytest.raises(PermissionDeniedError):
        get_proposal_details(
            other_editor,
            repo,
            open_itinerary.id,
            submitted_proposal.id,
        )


@pytest.mark.parametrize(
    "user_fixture",
    [
        "operator",
        "tourist",
        "logged_out_editor",
    ],
)
def test_unauthorized_users_cannot_list_proposals(
    user_fixture, request, repo, open_itinerary
):
    user = request.getfixturevalue(user_fixture)

    with pytest.raises(PermissionDeniedError):
        list_proposals(
            user, repo, open_itinerary.id
        )


@pytest.mark.parametrize(
    "user_fixture",
    [
        "operator",
        "tourist",
        "logged_out_editor",
    ],
)
def test_unauthorized_users_cannot_open_proposal(
    user_fixture,
    request,
    repo,
    open_itinerary,
    submitted_proposal,
):
    user = request.getfixturevalue(user_fixture)

    with pytest.raises(PermissionDeniedError):
        get_proposal_details(
            user,
            repo,
            open_itinerary.id,
            submitted_proposal.id,
        )


def test_anonymous_user_cannot_list_proposals(
    repo, open_itinerary
):
    with pytest.raises(PermissionDeniedError):
        list_proposals(
            None, repo, open_itinerary.id
        )


def test_anonymous_user_cannot_open_proposal(
    repo, open_itinerary, submitted_proposal
):
    with pytest.raises(PermissionDeniedError):
        get_proposal_details(
            None,
            repo,
            open_itinerary.id,
            submitted_proposal.id,
        )


def test_unknown_itinerary(
    editor, repo
):
    with pytest.raises(NotFoundError):
        list_proposals(
            editor, repo, "UNKNOWN"
        )


def test_unknown_proposal(
    editor, repo, open_itinerary
):
    with pytest.raises(NotFoundError):
        get_proposal_details(
            editor,
            repo,
            open_itinerary.id,
            "UNKNOWN",
        )


def test_proposal_from_different_itinerary(
    editor, repo, open_itinerary, submitted_proposal
):
    submitted_proposal.itinerary_id = "OTHER-ITINERARY"
    repo.save_proposal(submitted_proposal)

    with pytest.raises(NotFoundError):
        get_proposal_details(
            editor,
            repo,
            open_itinerary.id,
            submitted_proposal.id,
        )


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
    status, editor, repo, open_itinerary, submitted_proposal
):
    submitted_proposal.status = status
    repo.save_proposal(submitted_proposal)

    proposals = list_proposals(
        editor,
        repo,
        open_itinerary.id,
        status,
    )

    assert len(proposals) == 1
    assert proposals[0].status is status


def test_filter_excludes_other_statuses(
    editor, repo, open_itinerary, submitted_proposal
):
    submitted_proposal.status = ProposalStatus.APPROVED
    repo.save_proposal(submitted_proposal)

    proposals = list_proposals(
        editor,
        repo,
        open_itinerary.id,
        ProposalStatus.PENDING,
    )

    assert proposals == []


def test_unfiltered_list_includes_decided_proposals(
    editor, repo, open_itinerary, submitted_proposal
):
    submitted_proposal.status = ProposalStatus.REJECTED
    repo.save_proposal(submitted_proposal)

    proposals = list_proposals(
        editor,
        repo,
        open_itinerary.id,
    )

    assert len(proposals) == 1
    assert proposals[0].status is ProposalStatus.REJECTED
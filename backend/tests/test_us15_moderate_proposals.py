"""Business logic tests for US15 - Approve or reject experience proposals."""

import pytest

from itinerary_system.errors import (
    InvalidStatusError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)
from itinerary_system.models import ProposalStatus
from itinerary_system.us07_propose_experience import propose_experience
from itinerary_system.us15_moderate_proposals import (
    approve_proposal,
    reject_proposal,
)
from test_us07_propose_experience import (
    open_itinerary,
    operator,
    proposal_data,
)


@pytest.fixture
def pending_proposal(operator, repo, proposal_data):
    return propose_experience(operator, repo, **proposal_data)


def test_ac01_ac02_ac05_editor_approves_pending_proposal(
    editor, repo, open_itinerary, pending_proposal
):
    result = approve_proposal(
        editor, repo, open_itinerary.id, pending_proposal.id
    )

    assert result.status is ProposalStatus.APPROVED
    assert result.decided_by == editor.id
    assert result.decided_at is not None
    assert result.rejection_reason is None

    saved = repo.get_proposal(pending_proposal.id)
    assert saved.status is ProposalStatus.APPROVED
    assert saved.decided_by == editor.id
    assert saved.decided_at == result.decided_at


def test_ac03_ac04_ac05_editor_rejects_pending_proposal_with_reason(
    editor, repo, open_itinerary, pending_proposal
):
    result = reject_proposal(
        editor,
        repo,
        open_itinerary.id,
        pending_proposal.id,
        "  Not aligned with itinerary theme  ",
    )

    assert result.status is ProposalStatus.REJECTED
    assert result.rejection_reason == "Not aligned with itinerary theme"
    assert result.decided_by == editor.id
    assert result.decided_at is not None

    saved = repo.get_proposal(pending_proposal.id)
    assert saved.status is ProposalStatus.REJECTED
    assert saved.rejection_reason == "Not aligned with itinerary theme"


@pytest.mark.parametrize("reason", ["", "   ", None])
def test_ac03_reject_without_reason_is_prevented(
    editor, repo, open_itinerary, pending_proposal, reason
):
    with pytest.raises(ValidationError):
        reject_proposal(
            editor, repo, open_itinerary.id, pending_proposal.id, reason
        )

    assert repo.get_proposal(pending_proposal.id).status is ProposalStatus.PENDING


def test_ac06_cannot_decide_already_approved_proposal(
    editor, repo, open_itinerary, pending_proposal
):
    approve_proposal(editor, repo, open_itinerary.id, pending_proposal.id)

    with pytest.raises(InvalidStatusError):
        approve_proposal(editor, repo, open_itinerary.id, pending_proposal.id)

    with pytest.raises(InvalidStatusError):
        reject_proposal(
            editor, repo, open_itinerary.id, pending_proposal.id, "Too late"
        )


def test_ac06_cannot_decide_already_rejected_proposal(
    editor, repo, open_itinerary, pending_proposal
):
    reject_proposal(
        editor, repo, open_itinerary.id, pending_proposal.id, "Not suitable"
    )

    with pytest.raises(InvalidStatusError):
        reject_proposal(
            editor, repo, open_itinerary.id, pending_proposal.id, "Again"
        )

    with pytest.raises(InvalidStatusError):
        approve_proposal(editor, repo, open_itinerary.id, pending_proposal.id)


@pytest.mark.parametrize(
    "user_fixture",
    ["other_editor", "operator", "tourist", "logged_out_editor"],
)
def test_unauthorized_users_cannot_moderate(
    user_fixture, request, repo, open_itinerary, pending_proposal
):
    user = request.getfixturevalue(user_fixture)

    with pytest.raises(PermissionDeniedError):
        approve_proposal(user, repo, open_itinerary.id, pending_proposal.id)

    with pytest.raises(PermissionDeniedError):
        reject_proposal(
            user, repo, open_itinerary.id, pending_proposal.id, "No access"
        )


def test_anonymous_user_cannot_moderate(repo, open_itinerary, pending_proposal):
    with pytest.raises(PermissionDeniedError):
        approve_proposal(None, repo, open_itinerary.id, pending_proposal.id)


def test_unknown_itinerary_or_proposal_raises_not_found(
    editor, repo, open_itinerary, pending_proposal
):
    with pytest.raises(NotFoundError):
        approve_proposal(editor, repo, "UNKNOWN", pending_proposal.id)

    with pytest.raises(NotFoundError):
        approve_proposal(editor, repo, open_itinerary.id, "UNKNOWN")


def test_proposal_from_different_itinerary_raises_not_found(
    editor, repo, open_itinerary, pending_proposal
):
    pending_proposal.itinerary_id = "OTHER-ITINERARY"
    repo.save_proposal(pending_proposal)

    with pytest.raises(NotFoundError):
        approve_proposal(editor, repo, open_itinerary.id, pending_proposal.id)
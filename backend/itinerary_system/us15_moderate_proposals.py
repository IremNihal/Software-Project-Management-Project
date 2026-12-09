"""US15 - Approve or reject experience proposals."""

from __future__ import annotations

from .errors import InvalidStatusError, NotFoundError, ValidationError
from .models import ExperienceProposal, ProposalStatus, User, now_utc
from .permissions import (
    require_authenticated_editor,
    require_responsible_editor,
)
from .repository import ItineraryRepository


def _get_pending_proposal_for_editor(
    editor: User | None,
    repo: ItineraryRepository,
    itinerary_id: str,
    proposal_id: str,
) -> ExperienceProposal:
    """Verify editor permissions and ensure the proposal is pending."""
    require_authenticated_editor(editor)

    itinerary = repo.get(itinerary_id)
    require_responsible_editor(editor, itinerary)

    proposal = repo.get_proposal(proposal_id)

    if proposal.itinerary_id != itinerary_id:
        raise NotFoundError(
            "The proposal does not belong to this itinerary."
        )

    if proposal.status is not ProposalStatus.PENDING:
        raise InvalidStatusError(
            "Only pending proposals can be approved or rejected."
        )

    return proposal


def approve_proposal(
    editor: User | None,
    repo: ItineraryRepository,
    itinerary_id: str,
    proposal_id: str,
) -> ExperienceProposal:
    """Approve a pending experience proposal."""
    proposal = _get_pending_proposal_for_editor(
        editor, repo, itinerary_id, proposal_id
    )

    now = now_utc()
    proposal.status = ProposalStatus.APPROVED
    proposal.rejection_reason = None
    proposal.decided_by = editor.id
    proposal.decided_at = now
    proposal.updated_at = now

    repo.save_proposal(proposal)
    return proposal


def reject_proposal(
    editor: User | None,
    repo: ItineraryRepository,
    itinerary_id: str,
    proposal_id: str,
    reason: str,
) -> ExperienceProposal:
    """Reject a pending experience proposal with a mandatory reason."""
    proposal = _get_pending_proposal_for_editor(
        editor, repo, itinerary_id, proposal_id
    )

    if not isinstance(reason, str) or not reason.strip():
        raise ValidationError(["A rejection reason is required."])

    now = now_utc()
    proposal.status = ProposalStatus.REJECTED
    proposal.rejection_reason = reason.strip()
    proposal.decided_by = editor.id
    proposal.decided_at = now
    proposal.updated_at = now

    repo.save_proposal(proposal)
    return proposal
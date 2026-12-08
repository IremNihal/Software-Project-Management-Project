"""US14 - Review experience proposals."""

from .errors import NotFoundError
from .models import ExperienceProposal, ProposalStatus, User
from .permissions import (
    require_authenticated_editor,
    require_responsible_editor,
)
from .repository import ItineraryRepository


def list_proposals(
    editor: User | None,
    repo: ItineraryRepository,
    itinerary_id: str,
    status: ProposalStatus | None = None,
) -> list[ExperienceProposal]:
    """List proposals for an itinerary owned by the editor."""

    require_authenticated_editor(editor)

    itinerary = repo.get(itinerary_id)

    require_responsible_editor(editor, itinerary)

    proposals = repo.find_proposals_by_itinerary(
        itinerary_id
    )

    # Optionally filter proposals by their current status.
    if status is not None:
        proposals = [
            proposal
            for proposal in proposals
            if proposal.status is status
        ]

    return proposals


def get_proposal_details(
    editor: User | None,
    repo: ItineraryRepository,
    itinerary_id: str,
    proposal_id: str,
) -> ExperienceProposal:
    """Retrieve proposal details without changing its status."""

    require_authenticated_editor(editor)

    itinerary = repo.get(itinerary_id)

    require_responsible_editor(editor, itinerary)

    proposal = repo.get_proposal(proposal_id)

    # Ensure the proposal belongs to the requested itinerary.
    if proposal.itinerary_id != itinerary_id:
        raise NotFoundError(
            "The proposal does not belong to this itinerary."
        )

    return proposal
"""US14 - Review experience proposals: REST endpoints."""

from fastapi import APIRouter, Request

from ...models import ExperienceProposal, ProposalStatus
from ...repository import ItineraryRepository
from ...user_repository import UserRepository
from ...us03_order_stops import compute_segments
from ...us14_review_proposals import (
    list_proposals,
    get_proposal_details,
)
from ..dependencies import CurrentUser, Repo
from .us03_routes import SegmentOut
from .us07_routes import ProposalOut


router = APIRouter(
    prefix="/editor/itineraries/{itinerary_id}",
    tags=["US14 - Review experience proposals"],
)


class ProposalReviewOut(ProposalOut):
    """Complete proposal information for editor review."""

    operator_name: str | None = None
    segment: SegmentOut | None = None

    @classmethod
    def from_review(
        cls,
        proposal: ExperienceProposal,
        repo: ItineraryRepository,
        user_repo: UserRepository,
    ) -> "ProposalReviewOut":

        operator = user_repo.get_by_id(
            proposal.operator_id
        )

        itinerary = repo.get(proposal.itinerary_id)

        segment = next(
            (
                item
                for item in compute_segments(itinerary)
                if item.id == proposal.segment_id
            ),
            None,
        )

        proposal_data = ProposalOut.from_proposal(
            proposal
        ).model_dump()

        return cls(
            **proposal_data,
            operator_name=operator.name if operator else None,
            segment=(
                SegmentOut.from_segment(segment)
                if segment is not None
                else None
            ),
        )


@router.get(
    "/proposals",
    response_model=list[ProposalReviewOut],
    summary="List experience proposals for editor review",
)
def review_proposals(
    itinerary_id: str,
    request: Request,
    user: CurrentUser,
    repo: Repo,
    status: ProposalStatus | None = None,
):
    proposals = list_proposals(
        editor=user,
        repo=repo,
        itinerary_id=itinerary_id,
        status=status,
    )

    return [
        ProposalReviewOut.from_review(
            proposal,
            repo,
            request.app.state.user_repo,
        )
        for proposal in proposals
    ]


@router.get(
    "/proposals/{proposal_id}",
    response_model=ProposalReviewOut,
    summary="View complete experience proposal details",
)
def review_proposal_details(
    itinerary_id: str,
    proposal_id: str,
    request: Request,
    user: CurrentUser,
    repo: Repo,
):
    proposal = get_proposal_details(
        editor=user,
        repo=repo,
        itinerary_id=itinerary_id,
        proposal_id=proposal_id,
    )

    return ProposalReviewOut.from_review(
        proposal,
        repo,
        request.app.state.user_repo,
    )
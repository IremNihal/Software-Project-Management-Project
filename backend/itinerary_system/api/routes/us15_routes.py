"""US15 - Approve or reject experience proposals: REST endpoints."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from ...us15_moderate_proposals import approve_proposal, reject_proposal
from ..dependencies import CurrentUser, Repo
from .us07_routes import ProposalOut


router = APIRouter(
    prefix="/editor/itineraries/{itinerary_id}/proposals/{proposal_id}",
    tags=["US15 - Approve or reject proposals"],
)


class RejectProposalIn(BaseModel):
    reason: str


@router.post(
    "/approve",
    response_model=ProposalOut,
    summary="Approve a pending experience proposal",
)
def approve_experience_proposal(
    itinerary_id: str,
    proposal_id: str,
    user: CurrentUser,
    repo: Repo,
):
    proposal = approve_proposal(
        editor=user,
        repo=repo,
        itinerary_id=itinerary_id,
        proposal_id=proposal_id,
    )
    return ProposalOut.from_proposal(proposal)


@router.post(
    "/reject",
    response_model=ProposalOut,
    summary="Reject a pending experience proposal",
)
def reject_experience_proposal(
    itinerary_id: str,
    proposal_id: str,
    data: RejectProposalIn,
    user: CurrentUser,
    repo: Repo,
):
    proposal = reject_proposal(
        editor=user,
        repo=repo,
        itinerary_id=itinerary_id,
        proposal_id=proposal_id,
        reason=data.reason,
    )
    return ProposalOut.from_proposal(proposal)
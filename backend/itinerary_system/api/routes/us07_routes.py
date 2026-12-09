"""US07 - Experience proposal REST endpoints."""

from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter
from pydantic import BaseModel, Field
from ...errors import InvalidStatusError
from ...models import (
    ExperienceProposal,
    ItineraryStatus,
    ParticipationStatus,
    PriceType,
    ProposalStatus,
)
from ...permissions import require_authenticated_operator
from ...us03_order_stops import compute_segments
from ...us07_propose_experience import propose_experience
from ..dependencies import CurrentUser, Repo
from ..schemas import ItineraryOut
from .us03_routes import SegmentOut


router = APIRouter(
    prefix="/operator/itineraries",
    tags=["US07 - Propose optional experiences"],
)


class ProposalIn(BaseModel):
    segment_id: str
    title: str
    description: str
    latitude: float
    longitude: float
    price_type: PriceType
    price: Decimal | None = Field(
        default=None,
        description=(
            "Price in euros per person. "
            "Required for Paid experiences. "
            "Optional for Free experiences."
        ),
    )


class ProposalOut(BaseModel):
    id: str
    itinerary_id: str
    segment_id: str
    operator_id: str
    title: str
    description: str
    latitude: float
    longitude: float
    price_type: PriceType
    price: Decimal
    currency: str = "EUR"
    price_unit: str = "per person"
    status: ProposalStatus
    rejection_reason: str | None = None
    decided_by: str | None = None
    decided_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_proposal(
        cls, proposal: ExperienceProposal
    ) -> "ProposalOut":
        return cls.model_validate(
            proposal, from_attributes=True
        )

    @classmethod
    def from_proposal(
        cls, proposal: ExperienceProposal
    ) -> "ProposalOut":
        return cls.model_validate(
            proposal, from_attributes=True
        )


@router.get(
    "",
    response_model=list[ItineraryOut],
    summary="List itineraries open to participation",
)
def list_open_itineraries(user: CurrentUser, repo: Repo):
    require_authenticated_operator(user)

    itineraries = repo.find_by_status(
        ItineraryStatus.PUBLISHED
    )

    return [
        ItineraryOut.from_itinerary(itinerary)
        for itinerary in itineraries
        if itinerary.participation is ParticipationStatus.OPEN
    ]


@router.get(
    "/{itinerary_id}/segments",
    response_model=list[SegmentOut],
    summary="List available itinerary segments",
)
def list_available_segments(
    itinerary_id: str,
    user: CurrentUser,
    repo: Repo,
):
    require_authenticated_operator(user)

    itinerary = repo.get(itinerary_id)

    if (
        itinerary.status is not ItineraryStatus.PUBLISHED
        or itinerary.participation is not ParticipationStatus.OPEN
    ):
        raise InvalidStatusError(
            "The itinerary is not open to participation."
        )

    return [
        SegmentOut.from_segment(segment)
        for segment in compute_segments(itinerary)
    ]


@router.post(
    "/{itinerary_id}/proposals",
    response_model=ProposalOut,
    status_code=201,
    summary="Submit an optional experience proposal",
)
def submit_proposal(
    itinerary_id: str,
    data: ProposalIn,
    user: CurrentUser,
    repo: Repo,
):
    proposal = propose_experience(
        operator=user,
        repo=repo,
        itinerary_id=itinerary_id,
        segment_id=data.segment_id,
        title=data.title,
        description=data.description,
        latitude=data.latitude,
        longitude=data.longitude,
        price_type=data.price_type,
        price=data.price,
    )

    return ProposalOut.from_proposal(proposal)
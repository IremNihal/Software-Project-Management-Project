"""US06 - Open and close itinerary participation."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from ...models import ParticipationStatus
from ...us06_manage_participation import set_participation_status
from ..dependencies import CurrentUser, Repo
from ..schemas import ItineraryOut


router = APIRouter(
    prefix="/editor/itineraries/{itinerary_id}",
    tags=["US06 - Manage participation"],
)


class ParticipationIn(BaseModel):
    participation: ParticipationStatus


@router.patch(
    "/participation",
    response_model=ItineraryOut,
    summary="Open or close operator participation",
)
def change_participation(
    itinerary_id: str,
    data: ParticipationIn,
    user: CurrentUser,
    repo: Repo,
):
    itinerary = set_participation_status(
        user,
        repo,
        itinerary_id,
        data.participation,
    )

    return ItineraryOut.from_itinerary(itinerary)
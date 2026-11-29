"""US04 - Publish itinerary: REST endpoints  (GitHub issue #8)

    GET  /editor/itineraries/{itinerary_id}/publication-check   what is still missing (AC01, AC05)
    POST /editor/itineraries/{itinerary_id}/publish             confirm publication (AC02-AC06)

The user interface first calls publication-check, shows the editor what is
missing (if anything), and calls publish only when the editor confirms.
"""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from ...us04_publish_itinerary import preview_publication, publish_itinerary
from ..dependencies import CurrentUser, Repo
from ..schemas import ItineraryOut

router = APIRouter(
    prefix="/editor/itineraries/{itinerary_id}",
    tags=["US04 - Publish itinerary"],
)


class PublicationCheckOut(BaseModel):
    ready: bool
    shortcomings: list[str]


@router.get("/publication-check", response_model=PublicationCheckOut,
            summary="Check whether the itinerary can be published")
def check_publication(itinerary_id: str, user: CurrentUser, repo: Repo):
    shortcomings = preview_publication(user, repo, itinerary_id)
    return PublicationCheckOut(ready=not shortcomings, shortcomings=shortcomings)


@router.post("/publish", response_model=ItineraryOut, summary="Confirm publication")
def confirm_publication(itinerary_id: str, user: CurrentUser, repo: Repo):
    return ItineraryOut.from_itinerary(publish_itinerary(user, repo, itinerary_id))

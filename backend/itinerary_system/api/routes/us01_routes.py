"""US01 - Create draft itinerary: REST endpoints  (GitHub issue #1)

    POST /editor/itineraries                  create a draft (AC01-AC04)
    GET  /editor/itineraries                  list my drafts (AC05)
    GET  /editor/itineraries/{itinerary_id}   reopen a draft (AC05)
"""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict

from ...us01_create_itinerary import create_draft_itinerary, list_my_drafts, open_draft
from ..dependencies import CurrentUser, Repo
from ..schemas import ItineraryOut

router = APIRouter(prefix="/editor/itineraries", tags=["US01 - Create draft itinerary"])


class ItineraryIn(BaseModel):
    """Data typed by the editor. Missing fields are reported by the US01 rules."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "title": "Abbeys and Medieval Villages",
                    "theme": "Medieval heritage",
                    "description": "A route through abbeys, villages and fortresses.",
                    "geographic_area": "Umbria, Italy",
                }
            ]
        }
    )

    title: str | None = None
    theme: str | None = None
    description: str | None = None
    geographic_area: str | None = None


@router.post("", status_code=201, response_model=ItineraryOut, summary="Create a draft itinerary")
def create_itinerary(data: ItineraryIn, user: CurrentUser, repo: Repo):
    itinerary = create_draft_itinerary(
        user, repo, data.title, data.theme, data.description, data.geographic_area
    )
    return ItineraryOut.from_itinerary(itinerary)


@router.get("", response_model=list[ItineraryOut], summary="List my draft itineraries")
def get_my_drafts(user: CurrentUser, repo: Repo):
    return [ItineraryOut.from_itinerary(it) for it in list_my_drafts(user, repo)]


@router.get("/{itinerary_id}", response_model=ItineraryOut, summary="Reopen a draft itinerary")
def reopen_draft(itinerary_id: str, user: CurrentUser, repo: Repo):
    return ItineraryOut.from_itinerary(open_draft(user, repo, itinerary_id))

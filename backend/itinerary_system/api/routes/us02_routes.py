"""US02 - Add and edit geolocated fixed stops: REST endpoints  (GitHub issue #6)

    POST  /editor/itineraries/{itinerary_id}/stops            add a stop (AC01, AC04, AC05)
    GET   /editor/itineraries/{itinerary_id}/stops            list of stops (AC02)
    PATCH /editor/itineraries/{itinerary_id}/stops/{stop_id}  edit a stop (AC03, AC04, AC05)
    GET   /editor/itineraries/{itinerary_id}/map              map markers (AC02)
"""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict

from ...us02_manage_stops import add_stop, edit_stop, get_editor_map, list_stops
from ..dependencies import CurrentUser, Repo
from ..schemas import StopOut

router = APIRouter(
    prefix="/editor/itineraries/{itinerary_id}",
    tags=["US02 - Add and edit geolocated fixed stops"],
)


class StopIn(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "name": "Santa Maria Abbey",
                    "description": "Benedictine abbey founded in the 11th century.",
                    "latitude": 43.07,
                    "longitude": 12.62,
                }
            ]
        }
    )

    name: str | None = None
    description: str | None = None
    latitude: float | None = None
    longitude: float | None = None


class StopChanges(BaseModel):
    """Only the fields that are sent are changed."""

    model_config = ConfigDict(
        json_schema_extra={"examples": [{"name": "Santa Maria Abbey (cloister)"}]}
    )

    name: str | None = None
    description: str | None = None
    latitude: float | None = None
    longitude: float | None = None


class MapMarkerOut(BaseModel):
    number: int
    stop_id: str
    label: str
    latitude: float
    longitude: float


@router.post("/stops", status_code=201, response_model=StopOut, summary="Add a fixed stop")
def create_stop(itinerary_id: str, data: StopIn, user: CurrentUser, repo: Repo):
    stop = add_stop(user, repo, itinerary_id, data.name, data.description, data.latitude, data.longitude)
    return StopOut.from_stop(stop)


@router.get("/stops", response_model=list[StopOut], summary="List the fixed stops in visiting order")
def get_stops(itinerary_id: str, user: CurrentUser, repo: Repo):
    return [StopOut.from_stop(stop) for stop in list_stops(user, repo, itinerary_id)]


@router.patch("/stops/{stop_id}", response_model=StopOut, summary="Edit a fixed stop")
def change_stop(itinerary_id: str, stop_id: str, data: StopChanges, user: CurrentUser, repo: Repo):
    stop = edit_stop(
        user, repo, itinerary_id, stop_id,
        name=data.name, description=data.description,
        latitude=data.latitude, longitude=data.longitude,
    )
    return StopOut.from_stop(stop)


@router.get("/map", response_model=list[MapMarkerOut], summary="Stops as numbered map markers")
def get_map(itinerary_id: str, user: CurrentUser, repo: Repo):
    return get_editor_map(user, repo, itinerary_id)

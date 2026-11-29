"""US03 - Order fixed stops and calculate segments: REST endpoints  (GitHub issue #7)

    PUT /editor/itineraries/{itinerary_id}/stops/order   save a new order (AC01-AC05)
    GET /editor/itineraries/{itinerary_id}/segments      current segments (AC04)
"""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict

from ...us03_order_stops import Segment, get_segments, reorder_stops
from ..dependencies import CurrentUser, Repo

router = APIRouter(
    prefix="/editor/itineraries/{itinerary_id}",
    tags=["US03 - Order fixed stops and calculate segments"],
)


class StopOrderIn(BaseModel):
    """Every stop identifier of the itinerary, in the new visiting order."""

    model_config = ConfigDict(
        json_schema_extra={"examples": [{"stop_ids": ["STP-0002", "STP-0001", "STP-0003"]}]}
    )

    stop_ids: list[str]


class SegmentOut(BaseModel):
    id: str
    position: int
    from_stop_id: str
    from_stop_name: str
    to_stop_id: str
    to_stop_name: str
    distance_km: float

    @classmethod
    def from_segment(cls, segment: Segment) -> "SegmentOut":
        return cls(
            id=segment.id,
            position=segment.position,
            from_stop_id=segment.from_stop_id,
            from_stop_name=segment.from_stop_name,
            to_stop_id=segment.to_stop_id,
            to_stop_name=segment.to_stop_name,
            distance_km=segment.distance_km,
        )


@router.put("/stops/order", response_model=list[SegmentOut],
            summary="Save a new order of the stops (returns the new segments)")
def save_order(itinerary_id: str, data: StopOrderIn, user: CurrentUser, repo: Repo):
    segments = reorder_stops(user, repo, itinerary_id, data.stop_ids)
    return [SegmentOut.from_segment(segment) for segment in segments]


@router.get("/segments", response_model=list[SegmentOut], summary="Segments between consecutive stops")
def read_segments(itinerary_id: str, user: CurrentUser, repo: Repo):
    return [SegmentOut.from_segment(segment) for segment in get_segments(user, repo, itinerary_id)]

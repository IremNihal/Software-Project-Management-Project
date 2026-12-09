"""US17 - View available optional experiences: public REST endpoint."""

from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter
from pydantic import BaseModel

from ...models import PriceType
from ...us17_view_experiences import (
    SegmentExperiencesView,
    get_available_experiences,
)
from ..dependencies import Repo

router = APIRouter(
    prefix="/catalog/{itinerary_id}",
    tags=["US17 - View available optional experiences (public)"],
)


class FixedStopOut(BaseModel):
    item_type: str
    position: int
    stop_id: str
    name: str
    description: str
    latitude: float
    longitude: float


class AvailableExperienceOut(BaseModel):
    item_type: str
    id: str
    segment_id: str
    title: str
    short_description: str
    description: str
    latitude: float
    longitude: float
    operator_id: str
    price_type: PriceType
    price: Decimal
    currency: str
    price_unit: str
    price_display: str


class SegmentExperiencesOut(BaseModel):
    segment_id: str
    position: int
    from_stop_id: str
    from_stop_name: str
    to_stop_id: str
    to_stop_name: str
    distance_km: float
    experiences: list[AvailableExperienceOut]
    message: str

    @classmethod
    def from_view(cls, seg: SegmentExperiencesView) -> SegmentExperiencesOut:
        return cls(
            segment_id=seg.segment_id,
            position=seg.position,
            from_stop_id=seg.from_stop_id,
            from_stop_name=seg.from_stop_name,
            to_stop_id=seg.to_stop_id,
            to_stop_name=seg.to_stop_name,
            distance_km=seg.distance_km,
            experiences=[
                AvailableExperienceOut(**vars(exp)) for exp in seg.experiences
            ],
            message=seg.message,
        )


class ItineraryExperiencesOut(BaseModel):
    itinerary_id: str
    title: str
    theme: str
    description: str
    geographic_area: str
    fixed_stops: list[FixedStopOut]
    segments: list[SegmentExperiencesOut]


@router.get(
    "/experiences",
    response_model=ItineraryExperiencesOut,
    summary="View approved optional experiences grouped by itinerary segment",
)
def view_available_experiences(itinerary_id: str, repo: Repo):
    view = get_available_experiences(repo, itinerary_id)
    return ItineraryExperiencesOut(
        itinerary_id=view.itinerary_id,
        title=view.title,
        theme=view.theme,
        description=view.description,
        geographic_area=view.geographic_area,
        fixed_stops=[FixedStopOut(**vars(stop)) for stop in view.fixed_stops],
        segments=[SegmentExperiencesOut.from_view(seg) for seg in view.segments],
    )
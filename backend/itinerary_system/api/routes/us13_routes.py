"""US13 - Generate a personalized itinerary summary: REST endpoint."""

from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter
from pydantic import BaseModel

from ...models import PriceType
from ...us13_itinerary_summary import (
    PersonalizedItinerarySummary,
    generate_personalized_summary,
)
from ..dependencies import CurrentUser, Repo
from .us12_routes import SelectedExperiencesCostOut
from .us17_routes import FixedStopOut

router = APIRouter(
    prefix="/tourist/itineraries/{itinerary_id}/personalization",
    tags=["US13 - Generate personalized itinerary summary"],
)


class SummarySelectedExperienceOut(BaseModel):
    item_type: str
    experience_id: str
    segment_id: str
    segment_position: int
    from_stop_id: str
    from_stop_name: str
    to_stop_id: str
    to_stop_name: str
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


class SummarySegmentOut(BaseModel):
    segment_id: str
    position: int
    from_stop_id: str
    from_stop_name: str
    to_stop_id: str
    to_stop_name: str
    distance_km: float
    selected_experiences: list[SummarySelectedExperienceOut]


class PersonalizedItinerarySummaryOut(BaseModel):
    tourist_id: str
    itinerary_id: str
    title: str
    theme: str
    description: str
    geographic_area: str
    fixed_stops: list[FixedStopOut]
    segments: list[SummarySegmentOut]
    selected_experiences: list[SummarySelectedExperienceOut]
    selected_count: int
    total_cost: Decimal
    currency: str
    price_unit: str
    total_cost_display: str
    cost_scope_note: str
    cost_summary: SelectedExperiencesCostOut
    message: str
    can_modify_selection: bool
    includes_trip_expenses: bool
    booking_initiated: bool
    payment_initiated: bool

    @classmethod
    def from_summary(
        cls, summary: PersonalizedItinerarySummary
    ) -> PersonalizedItinerarySummaryOut:
        return cls(
            tourist_id=summary.tourist_id,
            itinerary_id=summary.itinerary_id,
            title=summary.title,
            theme=summary.theme,
            description=summary.description,
            geographic_area=summary.geographic_area,
            fixed_stops=[
                FixedStopOut(**vars(stop)) for stop in summary.fixed_stops
            ],
            segments=[
                SummarySegmentOut(
                    segment_id=seg.segment_id,
                    position=seg.position,
                    from_stop_id=seg.from_stop_id,
                    from_stop_name=seg.from_stop_name,
                    to_stop_id=seg.to_stop_id,
                    to_stop_name=seg.to_stop_name,
                    distance_km=seg.distance_km,
                    selected_experiences=[
                        SummarySelectedExperienceOut(**vars(exp))
                        for exp in seg.selected_experiences
                    ],
                )
                for seg in summary.segments
            ],
            selected_experiences=[
                SummarySelectedExperienceOut(**vars(exp))
                for exp in summary.selected_experiences
            ],
            selected_count=summary.selected_count,
            total_cost=summary.total_cost,
            currency=summary.currency,
            price_unit=summary.price_unit,
            total_cost_display=summary.total_cost_display,
            cost_scope_note=summary.cost_scope_note,
            cost_summary=SelectedExperiencesCostOut.from_cost(
                summary.cost_summary
            ),
            message=summary.message,
            can_modify_selection=summary.can_modify_selection,
            includes_trip_expenses=summary.includes_trip_expenses,
            booking_initiated=summary.booking_initiated,
            payment_initiated=summary.payment_initiated,
        )


@router.get(
    "/summary",
    response_model=PersonalizedItinerarySummaryOut,
    summary="Generate the personalized itinerary summary",
)
def get_personalized_itinerary_summary(
    itinerary_id: str, user: CurrentUser, repo: Repo
):
    summary = generate_personalized_summary(user, repo, itinerary_id)
    return PersonalizedItinerarySummaryOut.from_summary(summary)
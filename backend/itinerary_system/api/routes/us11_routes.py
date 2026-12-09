"""US11 - Select and deselect optional experiences: REST endpoints."""

from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter
from pydantic import BaseModel

from ...models import PriceType
from ...us11_select_experiences import (
    PersonalizationView,
    deselect_experience,
    get_personalization,
    select_experience,
)
from ...us12_calculate_cost import (
    SelectedExperiencesCost,
    calculate_selected_experiences_cost,
)
from ..dependencies import CurrentUser, Repo
from .us12_routes import SelectedExperiencesCostOut
from .us17_routes import FixedStopOut

router = APIRouter(
    prefix="/tourist/itineraries/{itinerary_id}/personalization",
    tags=["US11 - Select and deselect optional experiences"],
)


class SelectableExperienceOut(BaseModel):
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
    is_selected: bool
    can_select: bool
    can_deselect: bool


class PersonalizationSegmentOut(BaseModel):
    segment_id: str
    position: int
    from_stop_id: str
    from_stop_name: str
    to_stop_id: str
    to_stop_name: str
    distance_km: float
    experiences: list[SelectableExperienceOut]
    message: str


class PersonalizationOut(BaseModel):
    tourist_id: str
    itinerary_id: str
    title: str
    theme: str
    description: str
    geographic_area: str
    fixed_stops: list[FixedStopOut]
    segments: list[PersonalizationSegmentOut]
    selected_experience_ids: list[str]
    selected_experiences: list[SelectableExperienceOut]
    selected_count: int
    cost_summary: SelectedExperiencesCostOut
    booking_initiated: bool
    payment_initiated: bool

    @classmethod
    def from_view(
        cls, view: PersonalizationView, cost: SelectedExperiencesCost
    ) -> PersonalizationOut:
        return cls(
            tourist_id=view.tourist_id,
            itinerary_id=view.itinerary_id,
            title=view.title,
            theme=view.theme,
            description=view.description,
            geographic_area=view.geographic_area,
            fixed_stops=[FixedStopOut(**vars(stop)) for stop in view.fixed_stops],
            segments=[
                PersonalizationSegmentOut(
                    segment_id=seg.segment_id,
                    position=seg.position,
                    from_stop_id=seg.from_stop_id,
                    from_stop_name=seg.from_stop_name,
                    to_stop_id=seg.to_stop_id,
                    to_stop_name=seg.to_stop_name,
                    distance_km=seg.distance_km,
                    experiences=[
                        SelectableExperienceOut(**vars(exp))
                        for exp in seg.experiences
                    ],
                    message=seg.message,
                )
                for seg in view.segments
            ],
            selected_experience_ids=list(view.selected_experience_ids),
            selected_experiences=[
                SelectableExperienceOut(**vars(exp))
                for exp in view.selected_experiences
            ],
            selected_count=view.selected_count,
            cost_summary=SelectedExperiencesCostOut.from_cost(cost),
            booking_initiated=view.booking_initiated,
            payment_initiated=view.payment_initiated,
        )


@router.get(
    "",
    response_model=PersonalizationOut,
    summary="View itinerary with current experience selections",
)
def view_personalization(itinerary_id: str, user: CurrentUser, repo: Repo):
    view = get_personalization(user, repo, itinerary_id)
    cost = calculate_selected_experiences_cost(user, repo, itinerary_id)
    return PersonalizationOut.from_view(view, cost)


@router.post(
    "/experiences/{experience_id}",
    response_model=PersonalizationOut,
    summary="Select an approved optional experience",
)
def add_experience_to_personalization(
    itinerary_id: str,
    experience_id: str,
    user: CurrentUser,
    repo: Repo,
):
    view = select_experience(user, repo, itinerary_id, experience_id)
    cost = calculate_selected_experiences_cost(user, repo, itinerary_id)
    return PersonalizationOut.from_view(view, cost)


@router.delete(
    "/experiences/{experience_id}",
    response_model=PersonalizationOut,
    summary="Deselect a previously selected optional experience",
)
def remove_experience_from_personalization(
    itinerary_id: str,
    experience_id: str,
    user: CurrentUser,
    repo: Repo,
):
    view = deselect_experience(user, repo, itinerary_id, experience_id)
    cost = calculate_selected_experiences_cost(user, repo, itinerary_id)
    return PersonalizationOut.from_view(view, cost)
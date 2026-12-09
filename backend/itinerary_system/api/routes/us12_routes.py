"""US12 - Calculate the total cost of selected experiences: REST endpoint."""

from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter
from pydantic import BaseModel

from ...models import PriceType
from ...us12_calculate_cost import (
    SelectedExperiencesCost,
    calculate_selected_experiences_cost,
)
from ..dependencies import CurrentUser, Repo

router = APIRouter(
    prefix="/tourist/itineraries/{itinerary_id}/personalization",
    tags=["US12 - Calculate total cost of selected experiences"],
)


class SelectedExperienceCostItemOut(BaseModel):
    experience_id: str
    segment_id: str
    title: str
    price_type: PriceType
    price: Decimal
    currency: str
    price_unit: str
    price_display: str


class SelectedExperiencesCostOut(BaseModel):
    tourist_id: str
    itinerary_id: str
    total_cost: Decimal
    currency: str
    price_unit: str
    total_cost_display: str
    cost_scope_note: str
    selected_count: int
    paid_count: int
    free_count: int
    items: list[SelectedExperienceCostItemOut]
    includes_trip_expenses: bool
    booking_initiated: bool
    payment_initiated: bool

    @classmethod
    def from_cost(
        cls, cost: SelectedExperiencesCost
    ) -> SelectedExperiencesCostOut:
        return cls(
            tourist_id=cost.tourist_id,
            itinerary_id=cost.itinerary_id,
            total_cost=cost.total_cost,
            currency=cost.currency,
            price_unit=cost.price_unit,
            total_cost_display=cost.total_cost_display,
            cost_scope_note=cost.cost_scope_note,
            selected_count=cost.selected_count,
            paid_count=cost.paid_count,
            free_count=cost.free_count,
            items=[
                SelectedExperienceCostItemOut(**vars(item))
                for item in cost.items
            ],
            includes_trip_expenses=cost.includes_trip_expenses,
            booking_initiated=cost.booking_initiated,
            payment_initiated=cost.payment_initiated,
        )


@router.get(
    "/cost",
    response_model=SelectedExperiencesCostOut,
    summary="Calculate the total per-person cost of selected optional experiences",
)
def get_selected_experiences_cost(
    itinerary_id: str, user: CurrentUser, repo: Repo
):
    cost = calculate_selected_experiences_cost(user, repo, itinerary_id)
    return SelectedExperiencesCostOut.from_cost(cost)
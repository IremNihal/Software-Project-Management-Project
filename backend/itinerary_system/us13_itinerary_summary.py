"""US13 - Generate a personalized itinerary summary.

Acceptance conditions:
  AC01  The tourist can open a summary of the itinerary they are personalizing.
  AC02  The summary presents all fixed stops in the order defined by the editor.
  AC03  Selected experiences are listed indicating their associated segment.
  AC04  Unselected experiences do not appear among the chosen activities.
  AC05  The summary reports the total cost per person consistent with the
        current selection (via US12).
  AC06  If no optional experiences are selected, the summary still shows the
        itinerary of fixed stops.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from .models import PriceType, User
from .repository import ItineraryRepository
from .us11_select_experiences import get_personalization
from .us12_calculate_cost import (
    SelectedExperiencesCost,
    calculate_selected_experiences_cost,
    quantize_euros,
)
from .us17_view_experiences import FixedStopView

NO_SELECTED_EXPERIENCES_MESSAGE = (
    "No optional experiences have been selected. "
    "The summary includes all fixed stops of the itinerary."
)


@dataclass(frozen=True)
class SummarySelectedExperienceView:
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


@dataclass(frozen=True)
class SummarySegmentView:
    segment_id: str
    position: int
    from_stop_id: str
    from_stop_name: str
    to_stop_id: str
    to_stop_name: str
    distance_km: float
    selected_experiences: tuple[SummarySelectedExperienceView, ...]


@dataclass(frozen=True)
class PersonalizedItinerarySummary:
    tourist_id: str
    itinerary_id: str
    title: str
    theme: str
    description: str
    geographic_area: str
    fixed_stops: tuple[FixedStopView, ...]
    segments: tuple[SummarySegmentView, ...]
    selected_experiences: tuple[SummarySelectedExperienceView, ...]
    selected_count: int
    total_cost: Decimal
    currency: str
    price_unit: str
    total_cost_display: str
    cost_scope_note: str
    cost_summary: SelectedExperiencesCost
    message: str
    can_modify_selection: bool = True
    includes_trip_expenses: bool = False
    booking_initiated: bool = False
    payment_initiated: bool = False


def generate_personalized_summary(
    tourist: User | None,
    repo: ItineraryRepository,
    itinerary_id: str,
) -> PersonalizedItinerarySummary:
    """Build the tourist's personalized itinerary summary from current selections."""
    personalization = get_personalization(tourist, repo, itinerary_id)
    cost = calculate_selected_experiences_cost(tourist, repo, itinerary_id)

    summary_segments: list[SummarySegmentView] = []
    chosen_experiences: list[SummarySelectedExperienceView] = []

    for seg in personalization.segments:
        seg_chosen: list[SummarySelectedExperienceView] = []
        for exp in seg.experiences:
            if not exp.is_selected:
                continue
            item = SummarySelectedExperienceView(
                item_type=exp.item_type,
                experience_id=exp.id,
                segment_id=seg.segment_id,
                segment_position=seg.position,
                from_stop_id=seg.from_stop_id,
                from_stop_name=seg.from_stop_name,
                to_stop_id=seg.to_stop_id,
                to_stop_name=seg.to_stop_name,
                title=exp.title,
                short_description=exp.short_description,
                description=exp.description,
                latitude=exp.latitude,
                longitude=exp.longitude,
                operator_id=exp.operator_id,
                price_type=exp.price_type,
                price=quantize_euros(exp.price),
                currency=exp.currency,
                price_unit=exp.price_unit,
                price_display=exp.price_display,
            )
            seg_chosen.append(item)
            chosen_experiences.append(item)

        summary_segments.append(
            SummarySegmentView(
                segment_id=seg.segment_id,
                position=seg.position,
                from_stop_id=seg.from_stop_id,
                from_stop_name=seg.from_stop_name,
                to_stop_id=seg.to_stop_id,
                to_stop_name=seg.to_stop_name,
                distance_km=seg.distance_km,
                selected_experiences=tuple(seg_chosen),
            )
        )

    message = "" if chosen_experiences else NO_SELECTED_EXPERIENCES_MESSAGE

    return PersonalizedItinerarySummary(
        tourist_id=personalization.tourist_id,
        itinerary_id=personalization.itinerary_id,
        title=personalization.title,
        theme=personalization.theme,
        description=personalization.description,
        geographic_area=personalization.geographic_area,
        fixed_stops=personalization.fixed_stops,
        segments=tuple(summary_segments),
        selected_experiences=tuple(chosen_experiences),
        selected_count=len(chosen_experiences),
        total_cost=cost.total_cost,
        currency=cost.currency,
        price_unit=cost.price_unit,
        total_cost_display=cost.total_cost_display,
        cost_scope_note=cost.cost_scope_note,
        cost_summary=cost,
        message=message,
        can_modify_selection=True,
        includes_trip_expenses=cost.includes_trip_expenses,
        booking_initiated=False,
        payment_initiated=False,
    )
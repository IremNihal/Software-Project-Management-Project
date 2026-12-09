"""US12 - Calculate the total cost of selected optional experiences.

Acceptance conditions:
  AC01  Displays the sum in euros of the per-person prices of selected
        experiences only.
  AC02  Selecting a new paid experience increases the total by its price.
  AC03  Deselecting a paid experience decreases the total by its price.
  AC04  Free experiences contribute zero to the total.
  AC05  With no experiences selected, the displayed total is 0.00 euros.
  AC06  The value is clearly qualified as the cost of selected optional
        experiences for one person, not the total cost of the trip.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

from .models import ExperienceProposal, PriceType, User
from .repository import ItineraryRepository
from .us11_select_experiences import get_selected_approved_proposals

CURRENCY = "EUR"
PRICE_UNIT = "per person"
TWO_DECIMAL_PLACES = Decimal("0.01")
ZERO_EUROS = Decimal("0.00")
COST_SCOPE_NOTE = (
    "Total cost of selected optional experiences for one person. "
    "Does not include transportation, accommodation, or other travel expenses."
)


def quantize_euros(amount: Decimal) -> Decimal:
    """Normalize a monetary Decimal to exactly two decimal places."""
    return amount.quantize(TWO_DECIMAL_PLACES, rounding=ROUND_HALF_UP)


def format_euros_per_person(amount: Decimal) -> str:
    """Format a euro amount consistently with per-person qualification."""
    return f"{quantize_euros(amount):.2f} {CURRENCY} {PRICE_UNIT}"


@dataclass(frozen=True)
class SelectedExperienceCostItem:
    experience_id: str
    segment_id: str
    title: str
    price_type: PriceType
    price: Decimal
    currency: str
    price_unit: str
    price_display: str


@dataclass(frozen=True)
class SelectedExperiencesCost:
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
    items: tuple[SelectedExperienceCostItem, ...]
    includes_trip_expenses: bool = False
    booking_initiated: bool = False
    payment_initiated: bool = False


def calculate_cost_from_proposals(
    tourist_id: str,
    itinerary_id: str,
    selected_proposals: list[ExperienceProposal],
) -> SelectedExperiencesCost:
    """Compute the per-person euro total from already-resolved selected proposals."""
    raw_total = ZERO_EUROS
    paid_count = 0
    free_count = 0
    items: list[SelectedExperienceCostItem] = []

    for proposal in selected_proposals:
        if proposal.price_type is PriceType.FREE:
            contribution = ZERO_EUROS
            price_display = "Free"
            free_count += 1
        else:
            raw_total += proposal.price
            contribution = quantize_euros(proposal.price)
            price_display = format_euros_per_person(contribution)
            paid_count += 1

        items.append(
            SelectedExperienceCostItem(
                experience_id=proposal.id,
                segment_id=proposal.segment_id,
                title=proposal.title,
                price_type=proposal.price_type,
                price=contribution,
                currency=CURRENCY,
                price_unit=PRICE_UNIT,
                price_display=price_display,
            )
        )

    total = quantize_euros(raw_total)

    return SelectedExperiencesCost(
        tourist_id=tourist_id,
        itinerary_id=itinerary_id,
        total_cost=total,
        currency=CURRENCY,
        price_unit=PRICE_UNIT,
        total_cost_display=format_euros_per_person(total),
        cost_scope_note=COST_SCOPE_NOTE,
        selected_count=len(items),
        paid_count=paid_count,
        free_count=free_count,
        items=tuple(items),
        includes_trip_expenses=False,
        booking_initiated=False,
        payment_initiated=False,
    )


def calculate_selected_experiences_cost(
    tourist: User | None,
    repo: ItineraryRepository,
    itinerary_id: str,
) -> SelectedExperiencesCost:
    """Calculate the total per-person cost for the tourist's current selection."""
    selected_proposals = get_selected_approved_proposals(
        tourist, repo, itinerary_id
    )
    return calculate_cost_from_proposals(
        tourist_id=tourist.id,
        itinerary_id=itinerary_id,
        selected_proposals=selected_proposals,
    )
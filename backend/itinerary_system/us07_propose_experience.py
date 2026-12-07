"""US07 - Propose optional experiences.
US08 - Free and paid experience pricing.
"""

from decimal import Decimal, InvalidOperation
import math

from .errors import InvalidStatusError, ValidationError
from .models import (
    ExperienceProposal,
    ItineraryStatus,
    ParticipationStatus,
    PriceType,
    ProposalStatus,
    User,
)
from .permissions import require_authenticated_operator
from .repository import ItineraryRepository
from .us03_order_stops import compute_segments


def propose_experience(
    operator: User | None,
    repo: ItineraryRepository,
    itinerary_id: str,
    segment_id: str,
    title: str,
    description: str,
    latitude: float,
    longitude: float,
    price_type: PriceType,
    price: Decimal | None = None,
) -> ExperienceProposal:
    """Validate and save an operator's experience proposal."""

    require_authenticated_operator(operator)

    itinerary = repo.get(itinerary_id)

    if itinerary.status is not ItineraryStatus.PUBLISHED:
        raise InvalidStatusError(
            "Only published itineraries can receive proposals."
        )

    if itinerary.participation is not ParticipationStatus.OPEN:
        raise InvalidStatusError(
            "The itinerary is closed to participation."
        )

    problems = []

    # Validate the associated segment.
    valid_segment_ids = {
        segment.id for segment in compute_segments(itinerary)
    }

    if segment_id not in valid_segment_ids:
        problems.append(
            "The segment must belong to the selected itinerary."
        )

    # Validate mandatory descriptive fields.
    if not isinstance(title, str) or not title.strip():
        problems.append("Title is required.")

    if not isinstance(description, str) or not description.strip():
        problems.append("Description is required.")

    # Validate geographic coordinates.
    if (
        not isinstance(latitude, (int, float))
        or not math.isfinite(latitude)
        or not -90 <= latitude <= 90
    ):
        problems.append("Latitude must be between -90 and 90.")

    if (
        not isinstance(longitude, (int, float))
        or not math.isfinite(longitude)
        or not -180 <= longitude <= 180
    ):
        problems.append("Longitude must be between -180 and 180.")

    # US08 - Validate experience pricing.
    # All prices are expressed in euros per person.

    amount = None

    if not isinstance(price_type, PriceType):
        problems.append("Price type must be Free or Paid.")

    elif price_type is PriceType.FREE and price is None:
        amount = Decimal("0.00")

    elif price is None:
        problems.append(
            "A price in euros per person is required for paid experiences."
        )

    else:
        try:
            amount = Decimal(str(price))

            if not amount.is_finite():
                problems.append("Price must be a finite number.")

            elif price_type is PriceType.FREE:
                if amount != 0:
                    problems.append(
                        "Free experiences must have zero price."
                    )
                else:
                    amount = Decimal("0.00")

            elif price_type is PriceType.PAID and amount <= 0:
                problems.append(
                    "Paid experiences must have a price greater than zero."
                )

        except (InvalidOperation, ValueError, TypeError):
            problems.append("A valid numeric price is required.")

    # Do not save invalid proposals.
    if problems:
        raise ValidationError(problems)

    proposal = ExperienceProposal(
        id=repo.next_id("EXP"),
        itinerary_id=itinerary_id,
        segment_id=segment_id,
        operator_id=operator.id,
        title=title.strip(),
        description=description.strip(),
        latitude=latitude,
        longitude=longitude,
        price_type=price_type,
        price=amount,
        status=ProposalStatus.PENDING,
    )

    repo.save_proposal(proposal)

    return proposal
"""US06 - Open and close itinerary participation."""

from __future__ import annotations

from .errors import InvalidStatusError, ValidationError
from .models import (
    Itinerary,
    ItineraryStatus,
    ParticipationStatus,
    User,
    now_utc,
)
from .permissions import (
    require_authenticated_editor,
    require_responsible_editor,
)
from .repository import ItineraryRepository


def set_participation_status(
    user: User | None,
    repo: ItineraryRepository,
    itinerary_id: str,
    participation: ParticipationStatus,
) -> Itinerary:
    """Change participation status for a published itinerary."""

    require_authenticated_editor(user)

    itinerary = repo.get(itinerary_id)

    require_responsible_editor(user, itinerary)

    if itinerary.status is not ItineraryStatus.PUBLISHED:
        raise InvalidStatusError(
            "Only published itineraries can change participation status."
        )

    if not isinstance(participation, ParticipationStatus):
        raise ValidationError(
            ["Invalid participation status."]
        ) 

    itinerary.participation = participation
    itinerary.updated_at = now_utc()

    repo.save(itinerary)

    return itinerary
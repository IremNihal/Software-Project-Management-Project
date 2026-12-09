"""Who is allowed to change an itinerary.

Rules used in Sprint 1:
  * only a logged-in user with the Editor role can manage itineraries;
  * only the responsible editor (the one who created it) can change it;
  * only itineraries in Draft status can be changed.
"""

from __future__ import annotations

from .errors import InvalidStatusError, PermissionDeniedError
from .models import Itinerary, ItineraryStatus, Role, User
from .repository import ItineraryRepository


def require_authenticated_editor(user: User | None) -> None:
    """Raise PermissionDeniedError unless ``user`` is a logged-in editor."""
    if user is None or not user.is_authenticated:
        raise PermissionDeniedError("You must be logged in to perform this action.")
    if user.role is not Role.EDITOR:
        raise PermissionDeniedError("Only editors can manage itineraries.")


def require_responsible_editor(user: User | None, itinerary: Itinerary) -> None:
    """Raise PermissionDeniedError unless ``user`` is the itinerary's responsible editor."""
    require_authenticated_editor(user)
    if itinerary.editor_id != user.id:
        raise PermissionDeniedError(
            f"Only the responsible editor can change itinerary '{itinerary.id}'."
        )


def get_editable_draft(
    user: User | None, repo: ItineraryRepository, itinerary_id: str
) -> Itinerary:
    """Load an itinerary that ``user`` is allowed to change.

    Checks, in this order: logged-in editor -> itinerary exists ->
    responsible editor -> status is Draft.
    """
    require_authenticated_editor(user)
    itinerary = repo.get(itinerary_id)
    require_responsible_editor(user, itinerary)
    if itinerary.status is not ItineraryStatus.DRAFT:
        raise InvalidStatusError(
            f"Itinerary '{itinerary_id}' is {itinerary.status.value}: "
            "only Draft itineraries can be changed."
        )
    return itinerary

def require_authenticated_operator(user: User | None) -> None:
    """Ensure that the user is an authenticated economic operator."""

    if user is None or not user.is_authenticated:
        raise PermissionDeniedError(
            "Authentication is required."
        )

    if user.role is not Role.OPERATOR:
        raise PermissionDeniedError(
            "Only economic operators can propose experiences."
        )
def require_authenticated_tourist(user: User | None) -> None:
    """Ensure that the user is an authenticated tourist."""
    if user is None or not user.is_authenticated:
        raise PermissionDeniedError("Authentication is required.")
    if user.role is not Role.TOURIST:
        raise PermissionDeniedError(
            "Only tourists can personalize itineraries."
        )
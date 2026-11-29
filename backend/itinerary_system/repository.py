"""Storage of itineraries.

Sprint 1 keeps the data in memory. A real database can replace this class
later without changing the user-story modules, because they only use the
methods below.
"""

from __future__ import annotations

import copy

from .errors import NotFoundError
from .models import Itinerary, ItineraryStatus


class ItineraryRepository:
    """Keeps itineraries in memory.

    The repository stores *copies*. A change made to an itinerary object is
    only kept after ``save()`` is called - just like pressing "Save" in a form.
    """

    def __init__(self) -> None:
        self._itineraries: dict[str, Itinerary] = {}
        self._counters: dict[str, int] = {}

    def next_id(self, prefix: str) -> str:
        """Return a new unique identifier, e.g. 'ITN-0001' or 'STP-0001'."""
        number = self._counters.get(prefix, 0) + 1
        self._counters[prefix] = number
        return f"{prefix}-{number:04d}"

    def save(self, itinerary: Itinerary) -> None:
        """Save (create or overwrite) an itinerary."""
        self._itineraries[itinerary.id] = copy.deepcopy(itinerary)

    def get(self, itinerary_id: str) -> Itinerary:
        """Return a copy of the saved itinerary, or raise NotFoundError."""
        if itinerary_id not in self._itineraries:
            raise NotFoundError(f"Itinerary '{itinerary_id}' does not exist.")
        return copy.deepcopy(self._itineraries[itinerary_id])

    def find_by_status(self, status: ItineraryStatus) -> list[Itinerary]:
        """Return copies of all itineraries with the given status."""
        return [copy.deepcopy(it) for it in self._itineraries.values() if it.status is status]

    def find_by_editor(self, editor_id: str) -> list[Itinerary]:
        """Return copies of all itineraries of one responsible editor."""
        return [copy.deepcopy(it) for it in self._itineraries.values() if it.editor_id == editor_id]

    def count(self) -> int:
        """Return how many itineraries are saved."""
        return len(self._itineraries)

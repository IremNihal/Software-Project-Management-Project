"""Storage of itineraries.

Sprint 1 keeps the data in memory. A real database can replace this class
later without changing the user-story modules, because they only use the
methods below.
"""

from __future__ import annotations

import copy

from .errors import NotFoundError
from .models import (
    Itinerary,
    ItineraryPersonalization,
    ItineraryStatus,
    ExperienceProposal,
)

class ItineraryRepository:
    """Keeps itineraries in memory.

    The repository stores *copies*. A change made to an itinerary object is
    only kept after ``save()`` is called - just like pressing "Save" in a form.
    """

    def __init__(self) -> None:
        self._itineraries: dict[str, Itinerary] = {}
        self._counters: dict[str, int] = {}
        self._proposals: dict[str, ExperienceProposal] = {}
        self._personalizations: dict[tuple[str, str], ItineraryPersonalization] = {}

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

    def save_proposal(self, proposal: ExperienceProposal) -> None:
        """Save or update an experience proposal."""
        self._proposals[proposal.id] = copy.deepcopy(proposal)

    def get_proposal(self, proposal_id: str) -> ExperienceProposal:
        """Retrieve a saved experience proposal."""
        if proposal_id not in self._proposals:
            raise NotFoundError(
                f"Proposal '{proposal_id}' does not exist."
            )
        return copy.deepcopy(self._proposals[proposal_id])

    def find_proposals_by_itinerary(
        self, itinerary_id: str
    ) -> list[ExperienceProposal]:
        """Return proposals associated with an itinerary."""
        return [
            copy.deepcopy(proposal)
            for proposal in self._proposals.values()
            if proposal.itinerary_id == itinerary_id
        ]

    def find_proposals_by_operator(
        self, operator_id: str
    ) -> list[ExperienceProposal]:
        """Return proposals belonging to an operator."""
        return [
            copy.deepcopy(proposal)
            for proposal in self._proposals.values()
            if proposal.operator_id == operator_id
        ]

    def count_proposals(self) -> int:
        """Return the number of saved proposals."""
        return len(self._proposals)

    def save_personalization(
        self, personalization: ItineraryPersonalization
    ) -> None:
        """Save or update a tourist's personalization for an itinerary."""
        key = (personalization.tourist_id, personalization.itinerary_id)
        self._personalizations[key] = copy.deepcopy(personalization)

    def get_personalization(
        self, tourist_id: str, itinerary_id: str
    ) -> ItineraryPersonalization | None:
        """Return a copy of the saved personalization, or None if not created yet."""
        key = (tourist_id, itinerary_id)
        if key not in self._personalizations:
            return None
        return copy.deepcopy(self._personalizations[key])

    def count_personalizations(self) -> int:
        """Return the number of saved personalizations."""
        return len(self._personalizations)
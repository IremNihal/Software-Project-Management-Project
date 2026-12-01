"""US05 - Browse published thematic itineraries  (GitHub issue #9)

As a tourist, I want to browse the published thematic itineraries, so that I
can find visit routes consistent with my interests.

Acceptance conditions and where they are implemented:
  AC01  The tourist sees the list of Published itineraries without logging in
        (the functions below do not ask for a user) ..... browse_published_itineraries()
  AC02  Each itinerary shows at least title, theme and a short description
        .................................................. ItinerarySummary
  AC03  Opening an itinerary shows the description, the fixed stops in order
        and their position on the map .................... view_published_itinerary()
  AC04  Draft itineraries are not listed and cannot be opened through the
        public views
  AC05  With no published itineraries an understandable message is shown
        .................................................. Catalog.message
"""

from __future__ import annotations

from dataclasses import dataclass

from .errors import NotFoundError
from .models import ItineraryStatus
from .repository import ItineraryRepository
from .us02_manage_stops import get_map_markers
from .us03_order_stops import Segment, compute_segments

SHORT_DESCRIPTION_LENGTH = 120
NO_ITINERARIES_MESSAGE = (
    "There are no published itineraries yet. Please come back soon to discover new routes!"
)
NOT_AVAILABLE_MESSAGE = "This itinerary is not available."


@dataclass(frozen=True)
class ItinerarySummary:
    """One line of the public catalog (AC02)."""

    id: str
    title: str
    theme: str
    short_description: str


@dataclass(frozen=True)
class Catalog:
    """The public list of itineraries.

    When ``items`` is empty, ``message`` explains why (AC05).
    """

    items: tuple[ItinerarySummary, ...]
    message: str = ""

    @property
    def is_empty(self) -> bool:
        return len(self.items) == 0


@dataclass(frozen=True)
class PublicStop:
    """A fixed stop as shown to tourists."""

    position: int  # 1 = first stop to visit
    name: str
    description: str
    latitude: float
    longitude: float


@dataclass(frozen=True)
class ItineraryDetail:
    """Everything a tourist sees when opening an itinerary (AC03)."""

    id: str
    title: str
    theme: str
    description: str
    geographic_area: str
    stops: tuple[PublicStop, ...]
    segments: tuple[Segment, ...]
    map_markers: tuple[dict, ...]


def shorten(text: str, max_length: int = SHORT_DESCRIPTION_LENGTH) -> str:
    """Return ``text`` cut to at most ``max_length`` characters, without cutting a word."""
    text = " ".join(text.split())  # also turns line breaks into single spaces
    if len(text) <= max_length:
        return text
    cut = text[: max_length - 3]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(" ,.;:") + "..."


def browse_published_itineraries(repo: ItineraryRepository) -> Catalog:
    """Return the public catalog, sorted by title (AC01, AC02, AC04, AC05)."""
    published = repo.find_by_status(ItineraryStatus.PUBLISHED)  # AC04: no drafts
    if not published:
        return Catalog(items=(), message=NO_ITINERARIES_MESSAGE)  # AC05

    published.sort(key=lambda it: it.title.casefold())
    items = tuple(
        ItinerarySummary(
            id=it.id,
            title=it.title,
            theme=it.theme,
            short_description=shorten(it.description),
        )
        for it in published
    )
    return Catalog(items=items)


def view_published_itinerary(repo: ItineraryRepository, itinerary_id: str) -> ItineraryDetail:
    """Return the public page of one published itinerary (AC03, AC04).

    A draft gets exactly the same answer as an itinerary that does not
    exist, so the public views do not even reveal that the draft exists.
    """
    try:
        itinerary = repo.get(itinerary_id)
    except NotFoundError:
        raise NotFoundError(NOT_AVAILABLE_MESSAGE) from None
    if itinerary.status is not ItineraryStatus.PUBLISHED:
        raise NotFoundError(NOT_AVAILABLE_MESSAGE)

    stops = tuple(
        PublicStop(
            position=position,
            name=stop.name,
            description=stop.description,
            latitude=stop.latitude,
            longitude=stop.longitude,
        )
        for position, stop in enumerate(itinerary.stops, start=1)
    )
    return ItineraryDetail(
        id=itinerary.id,
        title=itinerary.title,
        theme=itinerary.theme,
        description=itinerary.description,
        geographic_area=itinerary.geographic_area,
        stops=stops,
        segments=tuple(compute_segments(itinerary)),
        map_markers=tuple(get_map_markers(itinerary)),
    )

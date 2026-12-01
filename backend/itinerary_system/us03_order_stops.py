"""US03 - Order fixed stops and calculate segments  (GitHub issue #7)

As an editor, I want to define and modify the order of an itinerary's fixed
stops, so that I can establish the sequence in which the places of interest
are to be visited.

Acceptance conditions and where they are implemented:
  AC01  The editor sets an explicit sequence for the stops of a draft
        .................................................. reorder_stops()
  AC02  After reordering and saving, the stops are shown in the chosen order
  AC03  The sequence cannot contain duplicates or stops of other itineraries
        .................................................. validate_new_order()
  AC04  Segments are recalculated between each pair of consecutive stops
        .................................................. compute_segments(), get_segments()
  AC05  Changing the order does not alter the stops' descriptive or
        geographic data

A segment is the stretch between two consecutive fixed stops. For stops
A, B, C, D the segments are A-B, B-C and C-D. Segments are always computed
from the current order, so they can never be out of date.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .errors import ValidationError
from .models import Itinerary, User, now_utc
from .permissions import (
    get_editable_draft,
    require_authenticated_editor,
    require_responsible_editor,
)
from .repository import ItineraryRepository

EARTH_RADIUS_KM = 6371.0


@dataclass(frozen=True)
class Segment:
    """The stretch between two consecutive fixed stops."""

    position: int  # 1 for the first segment, 2 for the second...
    from_stop_id: str
    from_stop_name: str
    to_stop_id: str
    to_stop_name: str
    distance_km: float  # straight-line distance

    @property
    def id(self) -> str:
        """Identifier of the segment, built from its two stops."""
        return f"{self.from_stop_id}>{self.to_stop_id}"

    @property
    def label(self) -> str:
        return f"{self.from_stop_name} -> {self.to_stop_name}"


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Straight-line distance between two points on Earth (haversine formula)."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(delta_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    )
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def compute_segments(itinerary: Itinerary) -> list[Segment]:
    """Return the segments between each pair of consecutive stops (AC04)."""
    stops = itinerary.stops
    segments = []
    for position, (start, end) in enumerate(zip(stops, stops[1:]), start=1):
        segments.append(
            Segment(
                position=position,
                from_stop_id=start.id,
                from_stop_name=start.name,
                to_stop_id=end.id,
                to_stop_name=end.name,
                distance_km=round(
                    distance_km(start.latitude, start.longitude, end.latitude, end.longitude), 2
                ),
            )
        )
    return segments


def validate_new_order(itinerary: Itinerary, ordered_stop_ids: list[str]) -> list[str]:
    """Return the problems with a proposed order (AC03).

    The new order must list every stop of the itinerary exactly once:
    no duplicates, no stops of other itineraries and no forgotten stops.
    """
    problems = []
    existing_ids = [stop.id for stop in itinerary.stops]
    seen = set()
    for stop_id in ordered_stop_ids:
        if stop_id in seen:
            message = f"Stop '{stop_id}' appears more than once in the new order."
            if message not in problems:
                problems.append(message)
        elif stop_id not in existing_ids:
            problems.append(f"Stop '{stop_id}' does not belong to this itinerary.")
        seen.add(stop_id)
    for stop_id in existing_ids:
        if stop_id not in seen:
            problems.append(f"Stop '{stop_id}' is missing from the new order.")
    return problems


def reorder_stops(
    editor: User | None,
    repo: ItineraryRepository,
    itinerary_id: str,
    ordered_stop_ids: list[str],
) -> list[Segment]:
    """Save a new visiting order and return the recalculated segments (AC01-AC05).

    ``ordered_stop_ids`` is the list of stop identifiers in the new order,
    for example ["STP-0003", "STP-0001", "STP-0002"].
    """
    itinerary = get_editable_draft(editor, repo, itinerary_id)

    if isinstance(ordered_stop_ids, str) or not isinstance(ordered_stop_ids, (list, tuple)):
        raise ValidationError(["The new order must be a list of stop identifiers."])

    problems = validate_new_order(itinerary, list(ordered_stop_ids))
    if problems:
        raise ValidationError(problems)  # AC03: nothing is changed

    # AC05: the same Stop objects are only moved, their data is not touched.
    stops_by_id = {stop.id: stop for stop in itinerary.stops}
    itinerary.stops = [stops_by_id[stop_id] for stop_id in ordered_stop_ids]
    itinerary.updated_at = now_utc()
    repo.save(itinerary)  # AC02
    return compute_segments(itinerary)  # AC04


def get_segments(editor: User | None, repo: ItineraryRepository, itinerary_id: str) -> list[Segment]:
    """Return the current segments of an itinerary for its responsible editor (AC04)."""
    require_authenticated_editor(editor)
    itinerary = repo.get(itinerary_id)
    require_responsible_editor(editor, itinerary)
    return compute_segments(itinerary)

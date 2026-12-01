"""US02 - Add and edit geolocated fixed stops  (GitHub issue #6)

As an editor, I want to add and edit the geolocated fixed stops of an
itinerary, so that I can identify the places of interest that make up the route.

Acceptance conditions and where they are implemented:
  AC01  For a draft itinerary, the editor adds a stop with name, description
        and geographic coordinates ...................... add_stop()
  AC02  The added stop appears in the list of stops and on the map
        ................................................. list_stops(), get_editor_map()
  AC03  The editor edits a stop and sees the changes after saving
        ................................................. edit_stop()
  AC04  Coordinates outside latitude -90..90 / longitude -180..180 are
        rejected ........................................ validate_coordinates()
  AC05  An unauthorized editor cannot modify the stops
        ................................................. permissions.get_editable_draft()
"""

from __future__ import annotations

import math

from .errors import NotFoundError, ValidationError
from .models import Itinerary, Stop, User, now_utc
from .permissions import (
    get_editable_draft,
    require_authenticated_editor,
    require_responsible_editor,
)
from .repository import ItineraryRepository

MIN_LATITUDE, MAX_LATITUDE = -90.0, 90.0
MIN_LONGITUDE, MAX_LONGITUDE = -180.0, 180.0
MAX_NAME_LENGTH = 120
MAX_DESCRIPTION_LENGTH = 2000


# --- Validation --------------------------------------------------------------


def _to_number(value) -> float | None:
    """Convert ``value`` to a float. Return None if it is not a real number.

    Accepts 45, 45.5 and "45.5". Rejects text such as "abc", True/False,
    and the special values NaN / infinity.
    """
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(number) or math.isinf(number):
        return None
    return number


def validate_coordinates(latitude, longitude) -> list[str]:
    """Return the problems with a pair of coordinates (AC04)."""
    problems = []

    lat = _to_number(latitude)
    if lat is None:
        problems.append("The latitude must be a number.")
    elif not MIN_LATITUDE <= lat <= MAX_LATITUDE:
        problems.append(f"The latitude must be between -90 and 90 (received {lat}).")

    lon = _to_number(longitude)
    if lon is None:
        problems.append("The longitude must be a number.")
    elif not MIN_LONGITUDE <= lon <= MAX_LONGITUDE:
        problems.append(f"The longitude must be between -180 and 180 (received {lon}).")

    return problems


def _validate_text(label: str, value, max_length: int) -> list[str]:
    if value is None or (isinstance(value, str) and not value.strip()):
        return [f"The stop {label} is mandatory."]
    if not isinstance(value, str):
        return [f"The stop {label} must be text."]
    if len(value.strip()) > max_length:
        return [f"The stop {label} must be at most {max_length} characters."]
    return []


def validate_stop_fields(name, description, latitude, longitude) -> list[str]:
    """Return every problem with the data of a stop (empty list = valid)."""
    return (
        _validate_text("name", name, MAX_NAME_LENGTH)
        + _validate_text("description", description, MAX_DESCRIPTION_LENGTH)
        + validate_coordinates(latitude, longitude)
    )


def _find_stop(itinerary: Itinerary, stop_id: str) -> Stop:
    for stop in itinerary.stops:
        if stop.id == stop_id:
            return stop
    raise NotFoundError(f"Stop '{stop_id}' does not belong to itinerary '{itinerary.id}'.")


# --- Actions -----------------------------------------------------------------


def add_stop(
    editor: User | None,
    repo: ItineraryRepository,
    itinerary_id: str,
    name: str,
    description: str,
    latitude,
    longitude,
) -> Stop:
    """Add a fixed stop at the end of a draft itinerary and save it (AC01)."""
    itinerary = get_editable_draft(editor, repo, itinerary_id)  # AC05 + draft only

    problems = validate_stop_fields(name, description, latitude, longitude)
    if problems:
        raise ValidationError(problems)  # AC04: nothing is saved

    stop = Stop(
        id=repo.next_id("STP"),
        name=name.strip(),
        description=description.strip(),
        latitude=_to_number(latitude),
        longitude=_to_number(longitude),
    )
    itinerary.stops.append(stop)
    itinerary.updated_at = now_utc()
    repo.save(itinerary)
    return stop


def edit_stop(
    editor: User | None,
    repo: ItineraryRepository,
    itinerary_id: str,
    stop_id: str,
    name: str | None = None,
    description: str | None = None,
    latitude=None,
    longitude=None,
) -> Stop:
    """Change the data of a stop and save it (AC03).

    Only the values that are given are changed; ``None`` means "keep the
    current value". If any new value is invalid, nothing is changed.
    """
    itinerary = get_editable_draft(editor, repo, itinerary_id)  # AC05 + draft only
    stop = _find_stop(itinerary, stop_id)

    new_name = stop.name if name is None else name
    new_description = stop.description if description is None else description
    new_latitude = stop.latitude if latitude is None else latitude
    new_longitude = stop.longitude if longitude is None else longitude

    problems = validate_stop_fields(new_name, new_description, new_latitude, new_longitude)
    if problems:
        raise ValidationError(problems)

    stop.name = new_name.strip()
    stop.description = new_description.strip()
    stop.latitude = _to_number(new_latitude)
    stop.longitude = _to_number(new_longitude)
    itinerary.updated_at = now_utc()
    repo.save(itinerary)
    return stop


def list_stops(editor: User | None, repo: ItineraryRepository, itinerary_id: str) -> list[Stop]:
    """Return the stops of an itinerary in visiting order (AC02)."""
    require_authenticated_editor(editor)
    itinerary = repo.get(itinerary_id)
    require_responsible_editor(editor, itinerary)
    return list(itinerary.stops)


def get_editor_map(editor: User | None, repo: ItineraryRepository, itinerary_id: str) -> list[dict]:
    """Return the map markers of an itinerary for its responsible editor (AC02)."""
    require_authenticated_editor(editor)
    itinerary = repo.get(itinerary_id)
    require_responsible_editor(editor, itinerary)
    return get_map_markers(itinerary)


def get_map_markers(itinerary: Itinerary) -> list[dict]:
    """Return the data needed to draw the stops on a map (AC02).

    One marker per stop, numbered in visiting order (1, 2, 3...).
    """
    return [
        {
            "number": number,
            "stop_id": stop.id,
            "label": stop.name,
            "latitude": stop.latitude,
            "longitude": stop.longitude,
        }
        for number, stop in enumerate(itinerary.stops, start=1)
    ]

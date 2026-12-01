"""US04 - Publish itinerary  (GitHub issue #8)

As an editor, I want to publish an itinerary while keeping the order of the
defined fixed stops, so that tourists can browse the route I designed.

Acceptance conditions and where they are implemented:
  AC01  Only an itinerary with title, theme, description and at least two
        valid fixed stops can be published ............. check_publication_requirements()
  AC02  When the editor confirms publication, the status changes from Draft
        to Published .................................... publish_itinerary()
  AC03  A published itinerary appears in the catalog that tourists browse
        (repository.find_by_status(PUBLISHED); shown to tourists by US05)
  AC04  The tourist sees exactly the fixed stops and their order as saved at
        publication time (stops of a Published itinerary can no longer be
        changed: US02 and US03 only work on Draft itineraries)
  AC05  If the prerequisites are not met, publication is prevented and the
        shortcomings are shown ......................... preview_publication(),
                                                          ValidationError.problems
  AC06  Publication does not open the itinerary to operator participation

Typical use in the user interface:
  1. preview_publication()  -> show the editor what is still missing (if anything)
  2. the editor presses "Confirm publication"
  3. publish_itinerary()
"""

from __future__ import annotations

from .errors import ValidationError
from .models import Itinerary, ItineraryStatus, User, now_utc
from .permissions import get_editable_draft
from .repository import ItineraryRepository
from .us02_manage_stops import validate_stop_fields

MIN_STOPS_TO_PUBLISH = 2


def check_publication_requirements(itinerary: Itinerary) -> list[str]:
    """Return what is missing before ``itinerary`` can be published (AC01, AC05)."""
    problems = []

    for label, value in (
        ("title", itinerary.title),
        ("theme", itinerary.theme),
        ("description", itinerary.description),
    ):
        if not isinstance(value, str) or not value.strip():
            problems.append(f"The {label} is missing.")

    valid_stops = 0
    for position, stop in enumerate(itinerary.stops, start=1):
        stop_problems = validate_stop_fields(
            stop.name, stop.description, stop.latitude, stop.longitude
        )
        if stop_problems:
            problems.append(f"Stop {position} ({stop.id}) is not valid: " + " ".join(stop_problems))
        else:
            valid_stops += 1

    if valid_stops < MIN_STOPS_TO_PUBLISH:
        problems.append(
            f"At least {MIN_STOPS_TO_PUBLISH} valid fixed stops are needed "
            f"(this itinerary has {valid_stops})."
        )
    return problems


def preview_publication(
    editor: User | None, repo: ItineraryRepository, itinerary_id: str
) -> list[str]:
    """Return the shortcomings without publishing (empty list = ready to publish)."""
    itinerary = get_editable_draft(editor, repo, itinerary_id)
    return check_publication_requirements(itinerary)


def publish_itinerary(
    editor: User | None, repo: ItineraryRepository, itinerary_id: str
) -> Itinerary:
    """Publish a draft after the editor has confirmed (AC02).

    Raises ValidationError with the list of shortcomings if the itinerary is
    not ready (AC05). In that case nothing changes and it stays a Draft.
    """
    itinerary = get_editable_draft(editor, repo, itinerary_id)  # responsible editor, Draft only

    problems = check_publication_requirements(itinerary)
    if problems:
        raise ValidationError(problems)

    itinerary.status = ItineraryStatus.PUBLISHED  # AC02
    itinerary.published_at = now_utc()
    itinerary.updated_at = itinerary.published_at
    # AC06: itinerary.participation is NOT changed - it stays Closed.
    repo.save(itinerary)  # AC03: now found by find_by_status(PUBLISHED)
    return itinerary

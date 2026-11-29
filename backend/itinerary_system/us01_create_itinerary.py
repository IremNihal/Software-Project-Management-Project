"""US01 - Create draft itinerary  (GitHub issue #1)

As an editor, I want to create a new thematic itinerary in draft status,
so that I can progressively define its contents before publication.

Acceptance conditions and where they are implemented:
  AC01  An authenticated editor creates an itinerary with at least title,
        theme, description and geographic area .......... create_draft_itinerary()
  AC02  The new itinerary is Draft and is not in the public catalog
  AC03  A unique identifier is assigned and the responsible editor recorded
  AC04  A missing or invalid mandatory field is reported and nothing is
        saved ............................................ validate_itinerary_fields()
  AC05  The editor can reopen the draft and find the saved data
        .................................................. open_draft(), list_my_drafts()
"""

from __future__ import annotations

from .errors import ValidationError
from .models import Itinerary, ItineraryStatus, User
from .permissions import get_editable_draft, require_authenticated_editor
from .repository import ItineraryRepository

# Maximum number of characters allowed for each mandatory field.
MAX_LENGTH = {
    "title": 120,
    "theme": 60,
    "description": 2000,
    "geographic_area": 120,
}


def validate_itinerary_fields(title, theme, description, geographic_area) -> list[str]:
    """Return the list of problems found (an empty list means 'all valid')."""
    values = {
        "title": title,
        "theme": theme,
        "description": description,
        "geographic_area": geographic_area,
    }
    problems = []
    for field_name, value in values.items():
        label = field_name.replace("_", " ")
        if value is None or (isinstance(value, str) and not value.strip()):
            problems.append(f"The {label} is mandatory.")
        elif not isinstance(value, str):
            problems.append(f"The {label} must be text.")
        elif len(value.strip()) > MAX_LENGTH[field_name]:
            problems.append(
                f"The {label} must be at most {MAX_LENGTH[field_name]} characters."
            )
    return problems


def create_draft_itinerary(
    editor: User | None,
    repo: ItineraryRepository,
    title: str,
    theme: str,
    description: str,
    geographic_area: str,
) -> Itinerary:
    """Create and save a new itinerary in Draft status (AC01-AC04)."""
    require_authenticated_editor(editor)  # AC01: only a logged-in editor

    problems = validate_itinerary_fields(title, theme, description, geographic_area)
    if problems:
        raise ValidationError(problems)  # AC04: report and do NOT save

    itinerary = Itinerary(
        id=repo.next_id("ITN"),  # AC03: unique identifier
        title=title.strip(),
        theme=theme.strip(),
        description=description.strip(),
        geographic_area=geographic_area.strip(),
        editor_id=editor.id,  # AC03: responsible editor
        status=ItineraryStatus.DRAFT,  # AC02: starts as Draft
    )
    repo.save(itinerary)
    return itinerary


def open_draft(editor: User | None, repo: ItineraryRepository, itinerary_id: str) -> Itinerary:
    """Reopen a saved draft of the responsible editor (AC05)."""
    return get_editable_draft(editor, repo, itinerary_id)


def list_my_drafts(editor: User | None, repo: ItineraryRepository) -> list[Itinerary]:
    """Return the drafts of the logged-in editor, oldest first (AC05)."""
    require_authenticated_editor(editor)
    drafts = [
        it for it in repo.find_by_editor(editor.id) if it.status is ItineraryStatus.DRAFT
    ]
    return sorted(drafts, key=lambda it: it.created_at)

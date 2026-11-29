"""Tests for US01 - Create draft itinerary (issue #1).

Each test name starts with the acceptance condition it verifies (ac01, ac02...).
"""

import pytest

from itinerary_system.errors import NotFoundError, PermissionDeniedError, ValidationError
from itinerary_system.models import ItineraryStatus
from itinerary_system.us01_create_itinerary import (
    create_draft_itinerary,
    list_my_drafts,
    open_draft,
)

# --- AC01: an authenticated editor can create an itinerary -----------------


def test_ac01_authenticated_editor_can_create_itinerary(repo, editor, itinerary_data):
    itinerary = create_draft_itinerary(editor, repo, **itinerary_data)

    assert itinerary.title == "Abbeys and Medieval Villages"
    assert itinerary.theme == "Medieval heritage"
    assert itinerary.description.startswith("A route through abbeys")
    assert itinerary.geographic_area == "Umbria, Italy"
    assert repo.count() == 1


def test_ac01_text_is_saved_without_extra_spaces(repo, editor, itinerary_data):
    itinerary_data["title"] = "   Abbeys and Medieval Villages   "

    itinerary = create_draft_itinerary(editor, repo, **itinerary_data)

    assert itinerary.title == "Abbeys and Medieval Villages"


def test_ac01_logged_out_editor_cannot_create(repo, logged_out_editor, itinerary_data):
    with pytest.raises(PermissionDeniedError):
        create_draft_itinerary(logged_out_editor, repo, **itinerary_data)
    assert repo.count() == 0


def test_ac01_anonymous_visitor_cannot_create(repo, itinerary_data):
    with pytest.raises(PermissionDeniedError):
        create_draft_itinerary(None, repo, **itinerary_data)
    assert repo.count() == 0


def test_ac01_tourist_cannot_create(repo, tourist, itinerary_data):
    with pytest.raises(PermissionDeniedError):
        create_draft_itinerary(tourist, repo, **itinerary_data)
    assert repo.count() == 0


# --- AC02: the new itinerary is Draft and not in the public catalog --------


def test_ac02_new_itinerary_has_draft_status(draft):
    assert draft.status is ItineraryStatus.DRAFT


def test_ac02_new_itinerary_is_not_in_public_catalog(repo, draft):
    # The public catalog only contains Published itineraries.
    assert repo.find_by_status(ItineraryStatus.PUBLISHED) == []


# --- AC03: unique identifier and responsible editor ------------------------


def test_ac03_each_itinerary_gets_a_unique_identifier(repo, editor, itinerary_data):
    ids = {create_draft_itinerary(editor, repo, **itinerary_data).id for _ in range(5)}

    assert len(ids) == 5


def test_ac03_responsible_editor_is_recorded(draft, editor):
    assert draft.editor_id == editor.id


# --- AC04: missing or invalid mandatory field -> reported, not saved -------


@pytest.mark.parametrize("field", ["title", "theme", "description", "geographic_area"])
@pytest.mark.parametrize("bad_value", ["", "    ", None])
def test_ac04_missing_mandatory_field_is_reported_and_not_saved(
    repo, editor, itinerary_data, field, bad_value
):
    itinerary_data[field] = bad_value

    with pytest.raises(ValidationError) as error:
        create_draft_itinerary(editor, repo, **itinerary_data)

    label = field.replace("_", " ")
    assert f"The {label} is mandatory." in error.value.problems
    assert repo.count() == 0


def test_ac04_title_that_is_too_long_is_rejected(repo, editor, itinerary_data):
    itinerary_data["title"] = "x" * 121

    with pytest.raises(ValidationError) as error:
        create_draft_itinerary(editor, repo, **itinerary_data)

    assert "at most 120 characters" in str(error.value)
    assert repo.count() == 0


def test_ac04_value_that_is_not_text_is_rejected(repo, editor, itinerary_data):
    itinerary_data["theme"] = 12345

    with pytest.raises(ValidationError) as error:
        create_draft_itinerary(editor, repo, **itinerary_data)

    assert "The theme must be text." in error.value.problems
    assert repo.count() == 0


def test_ac04_all_problems_are_reported_together(repo, editor):
    with pytest.raises(ValidationError) as error:
        create_draft_itinerary(editor, repo, "", "", "", "")

    assert len(error.value.problems) == 4


# --- AC05: the editor can reopen the draft and find the saved data ---------


def test_ac05_editor_can_reopen_draft_and_find_saved_data(repo, editor, draft):
    reopened = open_draft(editor, repo, draft.id)

    assert reopened.id == draft.id
    assert reopened.title == draft.title
    assert reopened.theme == draft.theme
    assert reopened.description == draft.description
    assert reopened.geographic_area == draft.geographic_area
    assert reopened.status is ItineraryStatus.DRAFT


def test_ac05_changes_that_are_not_saved_are_not_kept(repo, editor, draft):
    reopened = open_draft(editor, repo, draft.id)
    reopened.title = "Changed but never saved"

    assert open_draft(editor, repo, draft.id).title == "Abbeys and Medieval Villages"


def test_ac05_editor_sees_own_drafts_in_list(repo, editor, other_editor, itinerary_data):
    first = create_draft_itinerary(editor, repo, **itinerary_data)
    second = create_draft_itinerary(editor, repo, **itinerary_data)
    create_draft_itinerary(other_editor, repo, **itinerary_data)

    my_drafts = list_my_drafts(editor, repo)

    assert [it.id for it in my_drafts] == [first.id, second.id]


def test_ac05_other_editor_cannot_reopen_the_draft(repo, other_editor, draft):
    with pytest.raises(PermissionDeniedError):
        open_draft(other_editor, repo, draft.id)


def test_ac05_unknown_itinerary_is_reported(repo, editor):
    with pytest.raises(NotFoundError):
        open_draft(editor, repo, "ITN-9999")

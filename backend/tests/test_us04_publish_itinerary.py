"""Tests for US04 - Publish itinerary (issue #8)."""

import pytest

from itinerary_system.errors import InvalidStatusError, PermissionDeniedError, ValidationError
from itinerary_system.models import ItineraryStatus, ParticipationStatus, Stop
from itinerary_system.us01_create_itinerary import open_draft
from itinerary_system.us02_manage_stops import add_stop, edit_stop
from itinerary_system.us03_order_stops import reorder_stops
from itinerary_system.us04_publish_itinerary import preview_publication, publish_itinerary


def add_stops(repo, editor, itinerary_id, how_many):
    """Add ``how_many`` valid stops and return their ids."""
    return [
        add_stop(editor, repo, itinerary_id, f"Stop {n}", f"Place number {n}", 43.0 + n / 100, 12.6)
        .id
        for n in range(1, how_many + 1)
    ]


# --- AC01: title, theme, description and at least two valid stops ---------


def test_ac01_itinerary_with_all_data_and_two_stops_can_be_published(repo, editor, draft):
    add_stops(repo, editor, draft.id, 2)

    published = publish_itinerary(editor, repo, draft.id)

    assert published.status is ItineraryStatus.PUBLISHED


@pytest.mark.parametrize("how_many", [0, 1])
def test_ac01_itinerary_with_fewer_than_two_stops_cannot_be_published(
    repo, editor, draft, how_many
):
    add_stops(repo, editor, draft.id, how_many)

    with pytest.raises(ValidationError) as error:
        publish_itinerary(editor, repo, draft.id)

    assert (
        f"At least 2 valid fixed stops are needed (this itinerary has {how_many})."
        in error.value.problems
    )


@pytest.mark.parametrize("field", ["title", "theme", "description"])
def test_ac01_itinerary_without_title_theme_or_description_cannot_be_published(
    repo, editor, draft, field
):
    add_stops(repo, editor, draft.id, 2)
    itinerary = repo.get(draft.id)
    setattr(itinerary, field, "")  # simulate data that became empty
    repo.save(itinerary)

    with pytest.raises(ValidationError) as error:
        publish_itinerary(editor, repo, draft.id)

    assert f"The {field} is missing." in error.value.problems


def test_ac01_invalid_stops_are_not_counted(repo, editor, draft):
    add_stops(repo, editor, draft.id, 1)
    itinerary = repo.get(draft.id)
    # A stop with wrong coordinates saved by mistake (e.g. old imported data)
    itinerary.stops.append(Stop("STP-BAD", "Broken stop", "Wrong data", 999.0, 12.0))
    repo.save(itinerary)

    with pytest.raises(ValidationError) as error:
        publish_itinerary(editor, repo, draft.id)

    problems = " ".join(error.value.problems)
    assert "Stop 2 (STP-BAD) is not valid" in problems
    assert "(this itinerary has 1)" in problems


# --- AC02: confirming changes the status from Draft to Published ----------


def test_ac02_status_changes_from_draft_to_published(repo, editor, draft):
    add_stops(repo, editor, draft.id, 2)
    assert repo.get(draft.id).status is ItineraryStatus.DRAFT

    publish_itinerary(editor, repo, draft.id)

    saved = repo.get(draft.id)
    assert saved.status is ItineraryStatus.PUBLISHED
    assert saved.published_at is not None


def test_ac02_preview_does_not_publish(repo, editor, draft):
    add_stops(repo, editor, draft.id, 2)

    assert preview_publication(editor, repo, draft.id) == []  # ready
    assert repo.get(draft.id).status is ItineraryStatus.DRAFT  # still not published


def test_ac02_itinerary_cannot_be_published_twice(repo, editor, draft):
    add_stops(repo, editor, draft.id, 2)
    publish_itinerary(editor, repo, draft.id)

    with pytest.raises(InvalidStatusError):
        publish_itinerary(editor, repo, draft.id)


def test_ac02_only_the_responsible_editor_can_publish(repo, editor, other_editor, tourist, draft):
    add_stops(repo, editor, draft.id, 2)

    for user in (other_editor, tourist, None):
        with pytest.raises(PermissionDeniedError):
            publish_itinerary(user, repo, draft.id)

    assert repo.get(draft.id).status is ItineraryStatus.DRAFT


# --- AC03: the published itinerary appears in the tourists' catalog -------


def test_ac03_published_itinerary_is_in_the_catalog(repo, editor, draft):
    add_stops(repo, editor, draft.id, 2)

    publish_itinerary(editor, repo, draft.id)

    catalog_ids = [it.id for it in repo.find_by_status(ItineraryStatus.PUBLISHED)]
    assert catalog_ids == [draft.id]


# --- AC04: stops and order are kept exactly as at publication -------------


def test_ac04_stops_and_order_are_kept_as_at_publication(repo, editor, draft):
    a, b, c = add_stops(repo, editor, draft.id, 3)
    reorder_stops(editor, repo, draft.id, [c, a, b])
    before = [(s.id, s.name, s.latitude, s.longitude) for s in open_draft(editor, repo, draft.id).stops]

    publish_itinerary(editor, repo, draft.id)

    after = [(s.id, s.name, s.latitude, s.longitude) for s in repo.get(draft.id).stops]
    assert after == before


def test_ac04_stops_of_a_published_itinerary_cannot_be_changed(repo, editor, draft):
    a, b = add_stops(repo, editor, draft.id, 2)
    publish_itinerary(editor, repo, draft.id)

    with pytest.raises(InvalidStatusError):
        add_stop(editor, repo, draft.id, "Late stop", "Added after publication", 43.5, 12.5)
    with pytest.raises(InvalidStatusError):
        edit_stop(editor, repo, draft.id, a, name="Renamed")
    with pytest.raises(InvalidStatusError):
        reorder_stops(editor, repo, draft.id, [b, a])

    assert [s.id for s in repo.get(draft.id).stops] == [a, b]


# --- AC05: publication is prevented and the shortcomings are shown --------


def test_ac05_all_shortcomings_are_shown_and_nothing_changes(repo, editor, draft):
    itinerary = repo.get(draft.id)
    itinerary.theme = ""
    repo.save(itinerary)

    with pytest.raises(ValidationError) as error:
        publish_itinerary(editor, repo, draft.id)

    assert error.value.problems == [
        "The theme is missing.",
        "At least 2 valid fixed stops are needed (this itinerary has 0).",
    ]
    assert repo.get(draft.id).status is ItineraryStatus.DRAFT


def test_ac05_preview_lists_the_shortcomings(repo, editor, draft):
    add_stops(repo, editor, draft.id, 1)

    shortcomings = preview_publication(editor, repo, draft.id)

    assert shortcomings == ["At least 2 valid fixed stops are needed (this itinerary has 1)."]


# --- AC06: publication does not open participation to operators ----------


def test_ac06_publication_keeps_participation_closed(repo, editor, draft):
    add_stops(repo, editor, draft.id, 2)

    publish_itinerary(editor, repo, draft.id)

    assert repo.get(draft.id).participation is ParticipationStatus.CLOSED

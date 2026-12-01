"""Tests for US05 - Browse published thematic itineraries (issue #9)."""

import inspect

import pytest

from itinerary_system.errors import NotFoundError
from itinerary_system.us01_create_itinerary import create_draft_itinerary
from itinerary_system.us02_manage_stops import add_stop
from itinerary_system.us03_order_stops import reorder_stops
from itinerary_system.us04_publish_itinerary import publish_itinerary
from itinerary_system.us05_browse_itineraries import (
    NO_ITINERARIES_MESSAGE,
    NOT_AVAILABLE_MESSAGE,
    browse_published_itineraries,
    shorten,
    view_published_itinerary,
)


def make_itinerary(repo, editor, title, theme="Medieval heritage", description="A short route.",
                   publish=True):
    """Create an itinerary with two stops; publish it unless publish=False."""
    itinerary = create_draft_itinerary(editor, repo, title, theme, description, "Umbria, Italy")
    add_stop(editor, repo, itinerary.id, "Santa Maria Abbey", "Old abbey", 43.07, 12.62)
    add_stop(editor, repo, itinerary.id, "San Pietro Village", "Hill village", 43.01, 12.70)
    if publish:
        publish_itinerary(editor, repo, itinerary.id)
    return itinerary.id


# --- AC01: the list of published itineraries, without logging in ---------


def test_ac01_tourist_sees_published_itineraries_without_logging_in(repo, editor):
    itinerary_id = make_itinerary(repo, editor, "Abbeys and Medieval Villages")

    catalog = browse_published_itineraries(repo)  # no user is given

    assert [item.id for item in catalog.items] == [itinerary_id]


def test_ac01_public_functions_do_not_ask_for_a_user():
    for function in (browse_published_itineraries, view_published_itinerary):
        parameters = inspect.signature(function).parameters
        assert "user" not in parameters and "editor" not in parameters


# --- AC02: title, theme and short description for each itinerary --------


def test_ac02_each_item_shows_title_theme_and_short_description(repo, editor):
    make_itinerary(repo, editor, "Abbeys and Medieval Villages", "Medieval heritage",
                   "A route through abbeys and villages.")

    item = browse_published_itineraries(repo).items[0]

    assert item.title == "Abbeys and Medieval Villages"
    assert item.theme == "Medieval heritage"
    assert item.short_description == "A route through abbeys and villages."


def test_ac02_long_description_is_shortened(repo, editor):
    long_text = "Discover the abbeys of the valley. " * 20  # about 700 characters
    make_itinerary(repo, editor, "Long route", description=long_text)

    item = browse_published_itineraries(repo).items[0]

    assert len(item.short_description) <= 120
    assert item.short_description.endswith("...")


def test_ac02_shorten_does_not_cut_words():
    assert shorten("one two three four", max_length=12) == "one two..."
    assert shorten("short text", max_length=50) == "short text"


def test_ac02_catalog_is_sorted_by_title(repo, editor):
    make_itinerary(repo, editor, "Wine roads")
    make_itinerary(repo, editor, "abbeys of the north")
    make_itinerary(repo, editor, "Castles")

    titles = [item.title for item in browse_published_itineraries(repo).items]

    assert titles == ["abbeys of the north", "Castles", "Wine roads"]


# --- AC03: opening an itinerary shows description, stops in order, map ---


def test_ac03_detail_shows_description_and_stops_in_order(repo, editor):
    itinerary = create_draft_itinerary(editor, repo, "Abbeys", "Medieval heritage",
                                       "Full description of the route.", "Umbria, Italy")
    a = add_stop(editor, repo, itinerary.id, "A - Abbey", "First", 43.07, 12.62).id
    b = add_stop(editor, repo, itinerary.id, "B - Village", "Second", 43.01, 12.70).id
    c = add_stop(editor, repo, itinerary.id, "C - Monastery", "Third", 42.95, 12.85).id
    reorder_stops(editor, repo, itinerary.id, [c, a, b])  # the editor's chosen order
    publish_itinerary(editor, repo, itinerary.id)

    detail = view_published_itinerary(repo, itinerary.id)

    assert detail.description == "Full description of the route."
    assert [(s.position, s.name) for s in detail.stops] == [
        (1, "C - Monastery"),
        (2, "A - Abbey"),
        (3, "B - Village"),
    ]


def test_ac03_detail_shows_the_position_of_the_stops_on_the_map(repo, editor):
    itinerary_id = make_itinerary(repo, editor, "Abbeys")

    detail = view_published_itinerary(repo, itinerary_id)

    assert [(m["number"], m["label"], m["latitude"], m["longitude"]) for m in detail.map_markers] == [
        (1, "Santa Maria Abbey", 43.07, 12.62),
        (2, "San Pietro Village", 43.01, 12.70),
    ]
    assert (detail.stops[0].latitude, detail.stops[0].longitude) == (43.07, 12.62)
    assert len(detail.segments) == 1


# --- AC04: drafts are not listed and cannot be opened ---------------------


def test_ac04_drafts_are_not_in_the_list(repo, editor):
    published_id = make_itinerary(repo, editor, "Published route")
    make_itinerary(repo, editor, "Secret draft", publish=False)

    ids = [item.id for item in browse_published_itineraries(repo).items]

    assert ids == [published_id]


def test_ac04_draft_cannot_be_opened_through_the_public_view(repo, editor):
    draft_id = make_itinerary(repo, editor, "Secret draft", publish=False)

    with pytest.raises(NotFoundError) as error:
        view_published_itinerary(repo, draft_id)

    assert str(error.value) == NOT_AVAILABLE_MESSAGE


def test_ac04_draft_and_unknown_itinerary_get_the_same_answer(repo, editor):
    draft_id = make_itinerary(repo, editor, "Secret draft", publish=False)

    with pytest.raises(NotFoundError) as draft_error:
        view_published_itinerary(repo, draft_id)
    with pytest.raises(NotFoundError) as unknown_error:
        view_published_itinerary(repo, "ITN-9999")

    assert str(draft_error.value) == str(unknown_error.value)


# --- AC05: understandable message when nothing is published --------------


def test_ac05_empty_catalog_shows_a_message(repo):
    catalog = browse_published_itineraries(repo)

    assert catalog.is_empty
    assert catalog.message == NO_ITINERARIES_MESSAGE


def test_ac05_only_drafts_means_the_message_is_shown(repo, editor):
    make_itinerary(repo, editor, "Secret draft", publish=False)

    catalog = browse_published_itineraries(repo)

    assert catalog.is_empty
    assert catalog.message == NO_ITINERARIES_MESSAGE


def test_ac05_no_message_when_there_are_itineraries(repo, editor):
    make_itinerary(repo, editor, "Published route")

    catalog = browse_published_itineraries(repo)

    assert not catalog.is_empty
    assert catalog.message == ""

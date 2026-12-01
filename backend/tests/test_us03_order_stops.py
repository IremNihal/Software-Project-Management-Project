"""Tests for US03 - Order fixed stops and calculate segments (issue #7)."""

import pytest

from itinerary_system.errors import InvalidStatusError, PermissionDeniedError, ValidationError
from itinerary_system.models import ItineraryStatus
from itinerary_system.us01_create_itinerary import create_draft_itinerary, open_draft
from itinerary_system.us02_manage_stops import add_stop, list_stops
from itinerary_system.us03_order_stops import (
    compute_segments,
    distance_km,
    get_segments,
    reorder_stops,
)


@pytest.fixture
def stops(repo, editor, draft):
    """Add four stops A, B, C, D to the draft and return their ids in that order."""
    data = [
        ("A - Santa Maria Abbey", 43.07, 12.62),
        ("B - San Pietro Village", 43.01, 12.70),
        ("C - San Benedetto Monastery", 42.95, 12.85),
        ("D - Medieval Fortress", 42.90, 12.95),
    ]
    return [
        add_stop(editor, repo, draft.id, name, f"Description of {name}", lat, lon).id
        for name, lat, lon in data
    ]


def saved_order(repo, editor, itinerary_id):
    return [stop.id for stop in list_stops(editor, repo, itinerary_id)]


# --- AC01: the editor can set an explicit sequence --------------------------


def test_ac01_editor_can_set_an_explicit_sequence(repo, editor, draft, stops):
    a, b, c, d = stops

    reorder_stops(editor, repo, draft.id, [c, a, d, b])

    assert saved_order(repo, editor, draft.id) == [c, a, d, b]


# --- AC02: after saving, the stops are displayed in the chosen order --------


def test_ac02_reopened_draft_shows_the_chosen_order(repo, editor, draft, stops):
    a, b, c, d = stops
    reorder_stops(editor, repo, draft.id, [d, c, b, a])

    reopened = open_draft(editor, repo, draft.id)

    assert [stop.id for stop in reopened.stops] == [d, c, b, a]


def test_ac02_order_can_be_changed_several_times(repo, editor, draft, stops):
    a, b, c, d = stops
    reorder_stops(editor, repo, draft.id, [d, c, b, a])
    reorder_stops(editor, repo, draft.id, [b, a, c, d])

    assert saved_order(repo, editor, draft.id) == [b, a, c, d]


# --- AC03: no duplicates and no stops of other itineraries ------------------


def test_ac03_duplicate_stops_are_rejected(repo, editor, draft, stops):
    a, b, c, d = stops

    with pytest.raises(ValidationError) as error:
        reorder_stops(editor, repo, draft.id, [a, b, b, c, d])

    assert f"Stop '{b}' appears more than once in the new order." in error.value.problems
    assert saved_order(repo, editor, draft.id) == [a, b, c, d]  # unchanged


def test_ac03_stop_of_another_itinerary_is_rejected(repo, editor, draft, stops, itinerary_data):
    a, b, c, d = stops
    other = create_draft_itinerary(editor, repo, **itinerary_data)
    foreign = add_stop(editor, repo, other.id, "Elsewhere", "Not in this route", 41.9, 12.5).id

    with pytest.raises(ValidationError) as error:
        reorder_stops(editor, repo, draft.id, [a, b, c, d, foreign])

    assert f"Stop '{foreign}' does not belong to this itinerary." in error.value.problems
    assert saved_order(repo, editor, draft.id) == [a, b, c, d]


def test_ac03_forgotten_stop_is_rejected(repo, editor, draft, stops):
    a, b, c, d = stops

    with pytest.raises(ValidationError) as error:
        reorder_stops(editor, repo, draft.id, [d, c, a])

    assert f"Stop '{b}' is missing from the new order." in error.value.problems
    assert saved_order(repo, editor, draft.id) == [a, b, c, d]


def test_ac03_order_must_be_a_list(repo, editor, draft, stops):
    with pytest.raises(ValidationError):
        reorder_stops(editor, repo, draft.id, "STP-0001")


# --- AC04: segments are recalculated between consecutive stops --------------


def test_ac04_segments_connect_each_pair_of_consecutive_stops(repo, editor, draft, stops):
    a, b, c, d = stops

    segments = reorder_stops(editor, repo, draft.id, [a, b, c, d])

    assert [(s.position, s.from_stop_id, s.to_stop_id) for s in segments] == [
        (1, a, b),
        (2, b, c),
        (3, c, d),
    ]


def test_ac04_segments_are_recalculated_after_reordering(repo, editor, draft, stops):
    a, b, c, d = stops

    segments = reorder_stops(editor, repo, draft.id, [c, a, d, b])

    assert [(s.from_stop_id, s.to_stop_id) for s in segments] == [(c, a), (a, d), (d, b)]
    assert compute_segments(open_draft(editor, repo, draft.id)) == segments


def test_ac04_editor_gets_the_current_segments(repo, editor, other_editor, draft, stops):
    a, b, c, d = stops
    reorder_stops(editor, repo, draft.id, [d, c, b, a])

    segments = get_segments(editor, repo, draft.id)

    assert [(s.from_stop_id, s.to_stop_id) for s in segments] == [(d, c), (c, b), (b, a)]
    with pytest.raises(PermissionDeniedError):
        get_segments(other_editor, repo, draft.id)


def test_ac04_segments_include_a_newly_added_stop(repo, editor, draft, stops):
    new_stop = add_stop(editor, repo, draft.id, "E - Lake", "Lakeside view", 42.85, 13.0).id

    segments = compute_segments(open_draft(editor, repo, draft.id))

    assert len(segments) == 4
    assert segments[-1].to_stop_id == new_stop


def test_ac04_segment_distance_is_calculated(repo, editor, draft):
    first = add_stop(editor, repo, draft.id, "Point 1", "Equator", 0, 0)
    second = add_stop(editor, repo, draft.id, "Point 2", "One degree east", 0, 1)

    segment = compute_segments(open_draft(editor, repo, draft.id))[0]

    assert segment.id == f"{first.id}>{second.id}"
    assert segment.label == "Point 1 -> Point 2"
    assert segment.distance_km == pytest.approx(111.19, abs=0.01)


def test_ac04_less_than_two_stops_means_no_segments(repo, editor, draft):
    assert compute_segments(open_draft(editor, repo, draft.id)) == []

    add_stop(editor, repo, draft.id, "Only stop", "Alone", 43.0, 12.0)

    assert compute_segments(open_draft(editor, repo, draft.id)) == []


def test_distance_between_rome_and_milan_is_realistic():
    # Rome (41.9028, 12.4964) - Milan (45.4642, 9.1900): about 477 km in a straight line.
    assert distance_km(41.9028, 12.4964, 45.4642, 9.1900) == pytest.approx(477, abs=3)


# --- AC05: reordering does not alter the stops' data ------------------------


def test_ac05_reordering_keeps_the_stops_data_unchanged(repo, editor, draft, stops):
    a, b, c, d = stops

    def data_by_id():
        return {
            s.id: (s.name, s.description, s.latitude, s.longitude)
            for s in list_stops(editor, repo, draft.id)
        }

    before = data_by_id()
    reorder_stops(editor, repo, draft.id, [d, b, a, c])

    assert data_by_id() == before


# --- Permissions and status (same rules as US02) ----------------------------


def test_other_editor_cannot_reorder(repo, editor, other_editor, draft, stops):
    a, b, c, d = stops

    with pytest.raises(PermissionDeniedError):
        reorder_stops(other_editor, repo, draft.id, [d, c, b, a])

    assert saved_order(repo, editor, draft.id) == [a, b, c, d]


def test_published_itinerary_cannot_be_reordered(repo, editor, draft, stops):
    itinerary = repo.get(draft.id)
    itinerary.status = ItineraryStatus.PUBLISHED
    repo.save(itinerary)

    with pytest.raises(InvalidStatusError):
        reorder_stops(editor, repo, draft.id, list(reversed(stops)))

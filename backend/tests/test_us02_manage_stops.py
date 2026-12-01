"""Tests for US02 - Add and edit geolocated fixed stops (issue #6)."""

import pytest

from itinerary_system.errors import (
    InvalidStatusError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)
from itinerary_system.models import ItineraryStatus
from itinerary_system.us01_create_itinerary import open_draft
from itinerary_system.us02_manage_stops import (
    add_stop,
    edit_stop,
    get_editor_map,
    get_map_markers,
    list_stops,
)

ABBEY = {
    "name": "Santa Maria Abbey",
    "description": "Benedictine abbey founded in the 11th century.",
    "latitude": 43.0700,
    "longitude": 12.6200,
}


def add_abbey(repo, editor, itinerary_id):
    return add_stop(editor, repo, itinerary_id, **ABBEY)


# --- AC01: the editor can add a stop to a draft -----------------------------


def test_ac01_editor_can_add_a_stop_to_a_draft(repo, editor, draft):
    stop = add_abbey(repo, editor, draft.id)

    assert stop.id
    assert stop.name == "Santa Maria Abbey"
    assert stop.description == "Benedictine abbey founded in the 11th century."
    assert stop.latitude == 43.07
    assert stop.longitude == 12.62


def test_ac01_each_stop_gets_a_unique_identifier(repo, editor, draft):
    first = add_abbey(repo, editor, draft.id)
    second = add_abbey(repo, editor, draft.id)

    assert first.id != second.id


@pytest.mark.parametrize("field", ["name", "description"])
def test_ac01_stop_without_name_or_description_is_rejected(repo, editor, draft, field):
    data = dict(ABBEY)
    data[field] = "  "

    with pytest.raises(ValidationError) as error:
        add_stop(editor, repo, draft.id, **data)

    assert f"The stop {field} is mandatory." in error.value.problems
    assert list_stops(editor, repo, draft.id) == []


def test_ac01_stops_cannot_be_added_to_a_published_itinerary(repo, editor, draft):
    itinerary = repo.get(draft.id)
    itinerary.status = ItineraryStatus.PUBLISHED
    repo.save(itinerary)

    with pytest.raises(InvalidStatusError):
        add_abbey(repo, editor, draft.id)


# --- AC02: the stop appears in the list of stops and on the map -------------


def test_ac02_added_stop_appears_in_the_list_of_stops(repo, editor, draft):
    stop = add_abbey(repo, editor, draft.id)

    stops = list_stops(editor, repo, draft.id)

    assert [s.id for s in stops] == [stop.id]


def test_ac02_added_stop_appears_on_the_map(repo, editor, draft):
    first = add_abbey(repo, editor, draft.id)
    second = add_stop(editor, repo, draft.id, "San Pietro Village", "Hill village.", 43.01, 12.70)

    markers = get_map_markers(open_draft(editor, repo, draft.id))

    assert markers == [
        {"number": 1, "stop_id": first.id, "label": "Santa Maria Abbey",
         "latitude": 43.07, "longitude": 12.62},
        {"number": 2, "stop_id": second.id, "label": "San Pietro Village",
         "latitude": 43.01, "longitude": 12.70},
    ]


def test_ac02_editor_map_is_only_for_the_responsible_editor(repo, editor, other_editor, draft):
    stop = add_abbey(repo, editor, draft.id)

    assert [m["stop_id"] for m in get_editor_map(editor, repo, draft.id)] == [stop.id]
    with pytest.raises(PermissionDeniedError):
        get_editor_map(other_editor, repo, draft.id)


# --- AC03: the editor can edit a stop and see the changes after saving -------


def test_ac03_edited_stop_shows_the_changes_after_saving(repo, editor, draft):
    stop = add_abbey(repo, editor, draft.id)

    edit_stop(editor, repo, draft.id, stop.id, name="Santa Maria Abbey (cloister)",
              latitude=43.0711, longitude=12.6222)

    saved = list_stops(editor, repo, draft.id)[0]
    assert saved.name == "Santa Maria Abbey (cloister)"
    assert saved.latitude == 43.0711
    assert saved.longitude == 12.6222
    assert saved.description == ABBEY["description"]  # not given -> unchanged


def test_ac03_editing_one_stop_does_not_change_the_others(repo, editor, draft):
    first = add_abbey(repo, editor, draft.id)
    second = add_stop(editor, repo, draft.id, "San Pietro Village", "Hill village.", 43.01, 12.70)

    edit_stop(editor, repo, draft.id, first.id, description="New text")

    other = list_stops(editor, repo, draft.id)[1]
    assert (other.id, other.name, other.latitude) == (second.id, "San Pietro Village", 43.01)


def test_ac03_invalid_edit_changes_nothing(repo, editor, draft):
    stop = add_abbey(repo, editor, draft.id)

    with pytest.raises(ValidationError):
        edit_stop(editor, repo, draft.id, stop.id, name="", latitude=500)

    saved = list_stops(editor, repo, draft.id)[0]
    assert saved.name == ABBEY["name"]
    assert saved.latitude == ABBEY["latitude"]


def test_ac03_editing_an_unknown_stop_is_reported(repo, editor, draft):
    with pytest.raises(NotFoundError):
        edit_stop(editor, repo, draft.id, "STP-9999", name="Ghost")


# --- AC04: coordinates outside the valid ranges are rejected ----------------


@pytest.mark.parametrize(
    "latitude, longitude",
    [
        (90.0001, 0),       # latitude too high
        (-90.5, 0),         # latitude too low
        (0, 180.5),         # longitude too high
        (0, -181),          # longitude too low
        ("abc", 0),         # not a number
        (None, 0),          # missing
        (0, float("nan")),  # not a real number
        (True, 0),          # True/False is not a coordinate
    ],
)
def test_ac04_invalid_coordinates_are_rejected(repo, editor, draft, latitude, longitude):
    with pytest.raises(ValidationError):
        add_stop(editor, repo, draft.id, "Stop", "Description", latitude, longitude)

    assert list_stops(editor, repo, draft.id) == []


@pytest.mark.parametrize(
    "latitude, longitude",
    [(90, 180), (-90, -180), (0, 0), ("45.5", "9.19")],
)
def test_ac04_coordinates_on_the_limits_are_accepted(repo, editor, draft, latitude, longitude):
    stop = add_stop(editor, repo, draft.id, "Stop", "Description", latitude, longitude)

    assert stop.latitude == float(latitude)
    assert stop.longitude == float(longitude)


def test_ac04_edit_with_invalid_coordinates_is_rejected(repo, editor, draft):
    stop = add_abbey(repo, editor, draft.id)

    with pytest.raises(ValidationError) as error:
        edit_stop(editor, repo, draft.id, stop.id, longitude=-200)

    assert "longitude must be between -180 and 180" in str(error.value)


# --- AC05: an unauthorized editor cannot modify the stops -------------------


def test_ac05_other_editor_cannot_add_a_stop(repo, other_editor, editor, draft):
    with pytest.raises(PermissionDeniedError):
        add_abbey(repo, other_editor, draft.id)

    assert list_stops(editor, repo, draft.id) == []


def test_ac05_other_editor_cannot_edit_a_stop(repo, editor, other_editor, draft):
    stop = add_abbey(repo, editor, draft.id)

    with pytest.raises(PermissionDeniedError):
        edit_stop(other_editor, repo, draft.id, stop.id, name="Hacked")

    assert list_stops(editor, repo, draft.id)[0].name == ABBEY["name"]


def test_ac05_tourist_and_logged_out_user_cannot_add_stops(
    repo, editor, tourist, logged_out_editor, draft
):
    for user in (tourist, logged_out_editor, None):
        with pytest.raises(PermissionDeniedError):
            add_abbey(repo, user, draft.id)

    assert list_stops(editor, repo, draft.id) == []

"""Business logic tests for US18 - Visualize the personalized itinerary on a map."""

import copy
from decimal import Decimal

import pytest

from itinerary_system.errors import NotFoundError, PermissionDeniedError
from itinerary_system.models import (
    ItineraryStatus,
    PriceType,
    ProposalStatus,
    Role,
    User,
)
from itinerary_system.us07_propose_experience import propose_experience
from itinerary_system.us11_select_experiences import (
    deselect_experience,
    select_experience,
)
from itinerary_system.us15_moderate_proposals import (
    approve_proposal,
    reject_proposal,
)
from itinerary_system.us18_personalized_map import (
    FIXED_STOP_MARKER_STYLE,
    MAP_ROUTING_NOTE,
    SELECTED_EXPERIENCE_MARKER_STYLE,
    get_personalized_map_data,
    get_personalized_map_html,
)
from test_us07_propose_experience import open_itinerary, operator


def _make_approved_experience(
    editor, operator, repo, itinerary, title, lat, lon, price_type, price
):
    seg_id = f"{itinerary.stops[0].id}>{itinerary.stops[1].id}"
    proposal = propose_experience(
        operator,
        repo,
        itinerary.id,
        seg_id,
        title,
        "Guided local experience.",
        lat,
        lon,
        price_type,
        price,
    )
    return approve_proposal(editor, repo, itinerary.id, proposal.id)


def test_ac01_ac05_ac06_map_shows_all_fixed_stops_in_order_without_routing(
    tourist, repo, open_itinerary
):
    map_data = get_personalized_map_data(tourist, repo, open_itinerary.id)

    # AC01 & AC05: all fixed stops in exact editor order and traceable to Stop IDs
    assert len(map_data.fixed_stop_markers) == len(open_itinerary.stops)
    for idx, (marker, stop) in enumerate(
        zip(map_data.fixed_stop_markers, open_itinerary.stops), start=1
    ):
        assert marker.element_type == "fixed_stop"
        assert marker.stop_id == stop.id
        assert marker.number == idx
        assert marker.label == stop.name
        assert marker.latitude == stop.latitude
        assert marker.longitude == stop.longitude
        assert marker.marker_style == FIXED_STOP_MARKER_STYLE
        assert marker.highlighted is False

    assert map_data.selected_experience_markers == ()
    assert map_data.selected_count == 0

    # AC06: no driving directions or route optimization
    assert map_data.driving_directions_included is False
    assert map_data.route_optimization_applied is False
    assert map_data.routing_note == MAP_ROUTING_NOTE

    html_page = get_personalized_map_html(tourist, repo, open_itinerary.id)
    assert "leaflet" in html_page.lower()
    assert open_itinerary.stops[0].id in html_page
    assert open_itinerary.stops[1].id in html_page
    assert "Driving directions and route optimization are not calculated" in html_page


def test_ac02_ac03_ac05_selected_highlighted_distinct_and_unselected_excluded(
    editor, operator, tourist, repo, open_itinerary
):
    selected_exp = _make_approved_experience(
        editor, operator, repo, open_itinerary,
        "Abbey Wine Tasting", 43.08, 12.52, PriceType.PAID, Decimal("22.00"),
    )
    unselected_exp = _make_approved_experience(
        editor, operator, repo, open_itinerary,
        "Unselected Balloon Flight", 43.12, 12.60, PriceType.PAID, Decimal("180.00"),
    )
    # Pending and rejected proposals must also never appear
    seg_id = f"{open_itinerary.stops[0].id}>{open_itinerary.stops[1].id}"
    pending = propose_experience(
        operator, repo, open_itinerary.id, seg_id, "Pending Tour", "Desc",
        43.09, 12.53, PriceType.FREE, None,
    )
    rejected = propose_experience(
        operator, repo, open_itinerary.id, seg_id, "Rejected Tour", "Desc",
        43.09, 12.54, PriceType.FREE, None,
    )
    reject_proposal(editor, repo, open_itinerary.id, rejected.id, "Off theme")

    select_experience(tourist, repo, open_itinerary.id, selected_exp.id)

    map_data = get_personalized_map_data(tourist, repo, open_itinerary.id)

    # AC02: selected experience highlighted and visually distinct from fixed stops
    assert map_data.selected_count == 1
    exp_marker = map_data.selected_experience_markers[0]
    assert exp_marker.element_type == "optional_experience"
    assert exp_marker.experience_id == selected_exp.id
    assert exp_marker.segment_id == seg_id
    assert exp_marker.label == "Abbey Wine Tasting"
    assert exp_marker.latitude == 43.08
    assert exp_marker.longitude == 12.52
    assert exp_marker.highlighted is True
    assert exp_marker.is_selected is True
    assert exp_marker.marker_style == SELECTED_EXPERIENCE_MARKER_STYLE
    assert exp_marker.marker_style != FIXED_STOP_MARKER_STYLE

    # AC03: unselected, pending, and rejected experiences are not highlighted/included
    marker_ids = {m.experience_id for m in map_data.selected_experience_markers}
    assert unselected_exp.id not in marker_ids
    assert pending.id not in marker_ids
    assert rejected.id not in marker_ids

    html_page = get_personalized_map_html(tourist, repo, open_itinerary.id)
    assert "highlighted-experience-marker" in html_page
    assert selected_exp.id in html_page
    assert "Abbey Wine Tasting" in html_page
    assert unselected_exp.id not in html_page
    assert "Unselected Balloon Flight" not in html_page


def test_ac04_map_updates_consistently_on_select_deselect_and_withdrawal(
    editor, operator, tourist, repo, open_itinerary
):
    original_snapshot = repo.get(open_itinerary.id)

    exp1 = _make_approved_experience(
        editor, operator, repo, open_itinerary,
        "Olive Mill Visit", 43.07, 12.51, PriceType.FREE, None,
    )
    exp2 = _make_approved_experience(
        editor, operator, repo, open_itinerary,
        "Truffle Tasting", 43.11, 12.56, PriceType.PAID, Decimal("30.00"),
    )

    select_experience(tourist, repo, open_itinerary.id, exp1.id)
    select_experience(tourist, repo, open_itinerary.id, exp2.id)
    m1 = get_personalized_map_data(tourist, repo, open_itinerary.id)
    assert [m.experience_id for m in m1.selected_experience_markers] == [
        exp1.id,
        exp2.id,
    ]

    # Deselect exp1 -> removed from map immediately
    deselect_experience(tourist, repo, open_itinerary.id, exp1.id)
    m2 = get_personalized_map_data(tourist, repo, open_itinerary.id)
    assert [m.experience_id for m in m2.selected_experience_markers] == [exp2.id]
    html2 = get_personalized_map_html(tourist, repo, open_itinerary.id)
    assert exp1.id not in html2
    assert exp2.id in html2

    # Withdraw exp2 -> removed from map automatically
    exp2.status = ProposalStatus.WITHDRAWN
    repo.save_proposal(exp2)
    m3 = get_personalized_map_data(tourist, repo, open_itinerary.id)
    assert m3.selected_experience_markers == ()
    assert len(m3.fixed_stop_markers) == len(original_snapshot.stops)

    # Original itinerary remains completely untouched
    assert repo.get(open_itinerary.id) == original_snapshot


def test_map_is_isolated_per_tourist(
    editor, operator, tourist, repo, open_itinerary
):
    other_tourist = User(id="tu-2", name="Clara", role=Role.TOURIST)
    exp = _make_approved_experience(
        editor, operator, repo, open_itinerary,
        "Cheese Workshop", 43.06, 12.50, PriceType.PAID, Decimal("18.00"),
    )
    select_experience(tourist, repo, open_itinerary.id, exp.id)

    other_map = get_personalized_map_data(other_tourist, repo, open_itinerary.id)
    assert other_map.selected_experience_markers == ()
    assert len(other_map.fixed_stop_markers) == len(open_itinerary.stops)


def test_draft_and_unknown_itinerary_raise_not_found(tourist, repo, open_itinerary):
    draft = copy.deepcopy(open_itinerary)
    draft.id = "ITN-DRAFT"
    draft.status = ItineraryStatus.DRAFT
    repo.save(draft)

    with pytest.raises(NotFoundError, match="not available"):
        get_personalized_map_data(tourist, repo, draft.id)
    with pytest.raises(NotFoundError, match="not available"):
        get_personalized_map_html(tourist, repo, "UNKNOWN")


@pytest.mark.parametrize("role_fixture", ["editor", "operator", "logged_out_editor"])
def test_non_tourists_and_anonymous_cannot_view_personalized_map(
    request, role_fixture, repo, open_itinerary
):
    non_tourist = request.getfixturevalue(role_fixture)
    with pytest.raises(PermissionDeniedError):
        get_personalized_map_data(non_tourist, repo, open_itinerary.id)
    with pytest.raises(PermissionDeniedError):
        get_personalized_map_html(None, repo, open_itinerary.id)
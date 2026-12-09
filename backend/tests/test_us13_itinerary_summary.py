"""Business logic tests for US13 - Generate a personalized itinerary summary."""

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
from itinerary_system.us12_calculate_cost import calculate_selected_experiences_cost
from itinerary_system.us13_itinerary_summary import (
    NO_SELECTED_EXPERIENCES_MESSAGE,
    generate_personalized_summary,
)
from itinerary_system.us15_moderate_proposals import (
    approve_proposal,
    reject_proposal,
)
from test_us07_propose_experience import open_itinerary, operator


@pytest.fixture
def two_segment_itinerary(repo, open_itinerary):
    third_stop = copy.deepcopy(open_itinerary.stops[-1])
    third_stop.id = "s-3"
    third_stop.name = "Spoleto"
    third_stop.description = "Final fixed stop"
    third_stop.latitude = 42.73
    third_stop.longitude = 12.74
    open_itinerary.stops.append(third_stop)
    repo.save(open_itinerary)
    return repo.get(open_itinerary.id)


def _make_approved_on_segment(
    editor, operator, repo, itinerary_id, segment_id, title, price_type, price
):
    proposal = propose_experience(
        operator,
        repo,
        itinerary_id,
        segment_id,
        title,
        "Guided experience.",
        43.05,
        12.55,
        price_type,
        price,
    )
    return approve_proposal(editor, repo, itinerary_id, proposal.id)


def test_ac01_ac02_ac06_summary_without_selected_experiences_shows_fixed_stops(
    tourist, repo, two_segment_itinerary
):
    it_id = two_segment_itinerary.id
    summary = generate_personalized_summary(tourist, repo, it_id)

    assert summary.itinerary_id == it_id
    assert summary.tourist_id == tourist.id
    assert [s.stop_id for s in summary.fixed_stops] == [
        stop.id for stop in two_segment_itinerary.stops
    ]
    assert [s.position for s in summary.fixed_stops] == [1, 2, 3]
    assert all(s.item_type == "fixed_stop" for s in summary.fixed_stops)

    assert summary.selected_experiences == ()
    assert summary.selected_count == 0
    assert len(summary.segments) == 2
    assert all(seg.selected_experiences == () for seg in summary.segments)
    assert summary.total_cost == Decimal("0.00")
    assert summary.total_cost_display == "0.00 EUR per person"
    assert summary.message == NO_SELECTED_EXPERIENCES_MESSAGE
    assert summary.can_modify_selection is True
    assert summary.booking_initiated is False
    assert summary.payment_initiated is False


def test_ac01_to_ac05_summary_lists_selected_by_segment_excludes_unselected_and_matches_cost(
    editor, operator, tourist, repo, two_segment_itinerary
):
    it_id = two_segment_itinerary.id
    seg1 = f"{two_segment_itinerary.stops[0].id}>{two_segment_itinerary.stops[1].id}"
    seg2 = f"{two_segment_itinerary.stops[1].id}>{two_segment_itinerary.stops[2].id}"

    sel_seg1 = _make_approved_on_segment(
        editor, operator, repo, it_id, seg1,
        "Wine Tasting", PriceType.PAID, Decimal("18.50"),
    )
    sel_seg2_free = _make_approved_on_segment(
        editor, operator, repo, it_id, seg2,
        "Olive Mill Visit", PriceType.FREE, None,
    )
    sel_seg2_paid = _make_approved_on_segment(
        editor, operator, repo, it_id, seg2,
        "Truffle Lunch", PriceType.PAID, Decimal("31.50"),
    )
    # Unselected approved experience (must be excluded - AC04)
    unselected = _make_approved_on_segment(
        editor, operator, repo, it_id, seg1,
        "Unselected Helicopter Ride", PriceType.PAID, Decimal("250.00"),
    )
    # Pending and rejected experiences (must be excluded - AC04)
    pending = propose_experience(
        operator, repo, it_id, seg1, "Pending Walk", "Desc",
        43.05, 12.55, PriceType.FREE, None,
    )
    rejected = propose_experience(
        operator, repo, it_id, seg2, "Rejected Walk", "Desc",
        43.05, 12.55, PriceType.FREE, None,
    )
    reject_proposal(editor, repo, it_id, rejected.id, "Not suitable")

    select_experience(tourist, repo, it_id, sel_seg1.id)
    select_experience(tourist, repo, it_id, sel_seg2_free.id)
    select_experience(tourist, repo, it_id, sel_seg2_paid.id)

    summary = generate_personalized_summary(tourist, repo, it_id)
    expected_cost = calculate_selected_experiences_cost(tourist, repo, it_id)

    # AC02: fixed stops unchanged in editor-defined order
    assert [s.stop_id for s in summary.fixed_stops] == [
        stop.id for stop in two_segment_itinerary.stops
    ]

    # AC03 & AC04: only selected experiences with their associated segments
    chosen_ids = [exp.experience_id for exp in summary.selected_experiences]
    assert chosen_ids == [sel_seg1.id, sel_seg2_free.id, sel_seg2_paid.id]
    assert unselected.id not in chosen_ids
    assert pending.id not in chosen_ids
    assert rejected.id not in chosen_ids
    assert summary.selected_count == 3
    assert summary.message == ""

    assert summary.selected_experiences[0].segment_id == seg1
    assert summary.selected_experiences[0].segment_position == 1
    assert summary.selected_experiences[0].from_stop_name == two_segment_itinerary.stops[0].name
    assert summary.selected_experiences[0].to_stop_name == two_segment_itinerary.stops[1].name

    assert summary.selected_experiences[1].segment_id == seg2
    assert summary.selected_experiences[1].segment_position == 2
    assert summary.selected_experiences[2].segment_id == seg2
    assert summary.selected_experiences[2].segment_position == 2

    assert [e.experience_id for e in summary.segments[0].selected_experiences] == [
        sel_seg1.id
    ]
    assert [e.experience_id for e in summary.segments[1].selected_experiences] == [
        sel_seg2_free.id,
        sel_seg2_paid.id,
    ]

    # AC05: total cost matches US12 calculation
    assert summary.total_cost == expected_cost.total_cost == Decimal("50.00")
    assert summary.total_cost_display == expected_cost.total_cost_display == "50.00 EUR per person"
    assert summary.cost_summary == expected_cost


def test_summary_updates_immediately_after_deselection_and_withdrawal(
    editor, operator, tourist, repo, two_segment_itinerary
):
    it_id = two_segment_itinerary.id
    seg1 = f"{two_segment_itinerary.stops[0].id}>{two_segment_itinerary.stops[1].id}"

    exp1 = _make_approved_on_segment(
        editor, operator, repo, it_id, seg1,
        "Exp 1", PriceType.PAID, Decimal("20.00"),
    )
    exp2 = _make_approved_on_segment(
        editor, operator, repo, it_id, seg1,
        "Exp 2", PriceType.PAID, Decimal("15.00"),
    )

    select_experience(tourist, repo, it_id, exp1.id)
    select_experience(tourist, repo, it_id, exp2.id)

    deselect_experience(tourist, repo, it_id, exp1.id)
    s1 = generate_personalized_summary(tourist, repo, it_id)
    assert [e.experience_id for e in s1.selected_experiences] == [exp2.id]
    assert s1.total_cost == Decimal("15.00")

    # Exp 2 is later withdrawn -> disappears from summary and total resets to 0.00
    exp2.status = ProposalStatus.WITHDRAWN
    repo.save_proposal(exp2)
    s2 = generate_personalized_summary(tourist, repo, it_id)
    assert s2.selected_experiences == ()
    assert s2.total_cost == Decimal("0.00")
    assert s2.message == NO_SELECTED_EXPERIENCES_MESSAGE


def test_summary_is_isolated_per_tourist(
    editor, operator, tourist, repo, two_segment_itinerary
):
    it_id = two_segment_itinerary.id
    seg1 = f"{two_segment_itinerary.stops[0].id}>{two_segment_itinerary.stops[1].id}"
    other_tourist = User(id="tu-2", name="Clara", role=Role.TOURIST)

    exp = _make_approved_on_segment(
        editor, operator, repo, it_id, seg1,
        "Private Tour", PriceType.PAID, Decimal("40.00"),
    )
    select_experience(tourist, repo, it_id, exp.id)

    other_summary = generate_personalized_summary(other_tourist, repo, it_id)
    assert other_summary.selected_experiences == ()
    assert other_summary.total_cost == Decimal("0.00")
    assert len(other_summary.fixed_stops) == 3


def test_draft_and_unknown_itinerary_raise_not_found(
    tourist, repo, two_segment_itinerary
):
    draft = copy.deepcopy(two_segment_itinerary)
    draft.id = "ITN-DRAFT"
    draft.status = ItineraryStatus.DRAFT
    repo.save(draft)

    with pytest.raises(NotFoundError, match="not available"):
        generate_personalized_summary(tourist, repo, draft.id)
    with pytest.raises(NotFoundError, match="not available"):
        generate_personalized_summary(tourist, repo, "UNKNOWN")


@pytest.mark.parametrize("role_fixture", ["editor", "operator", "logged_out_editor"])
def test_non_tourists_and_anonymous_cannot_open_summary(
    request, role_fixture, repo, two_segment_itinerary
):
    non_tourist = request.getfixturevalue(role_fixture)
    with pytest.raises(PermissionDeniedError):
        generate_personalized_summary(non_tourist, repo, two_segment_itinerary.id)
    with pytest.raises(PermissionDeniedError):
        generate_personalized_summary(None, repo, two_segment_itinerary.id)
"""Business logic tests for US17 - View available optional experiences."""

import copy
from decimal import Decimal

import pytest

from itinerary_system.errors import NotFoundError
from itinerary_system.models import (
    ItineraryStatus,
    ParticipationStatus,
    PriceType,
    ProposalStatus,
)
from itinerary_system.us07_propose_experience import propose_experience
from itinerary_system.us15_moderate_proposals import (
    approve_proposal,
    reject_proposal,
)
from itinerary_system.us17_view_experiences import (
    NO_EXPERIENCES_MESSAGE,
    get_available_experiences,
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


def test_ac01_ac02_ac04_approved_experiences_grouped_by_segment(
    editor, operator, repo, two_segment_itinerary
):
    it_id = two_segment_itinerary.id
    seg1 = f"{two_segment_itinerary.stops[0].id}>{two_segment_itinerary.stops[1].id}"
    seg2 = f"{two_segment_itinerary.stops[1].id}>{two_segment_itinerary.stops[2].id}"

    p1 = propose_experience(
        operator, repo, it_id, seg1, "Wine Tasting", "Local cellar visit.",
        43.09, 12.50, PriceType.PAID, Decimal("25.00"),
    )
    p2 = propose_experience(
        operator, repo, it_id, seg2, "Olive Mill Tour", "Free oil tasting.",
        42.90, 12.68, PriceType.FREE, None,
    )
    approve_proposal(editor, repo, it_id, p1.id)
    approve_proposal(editor, repo, it_id, p2.id)

    view = get_available_experiences(repo, it_id)

    assert len(view.fixed_stops) == 3
    assert all(s.item_type == "fixed_stop" for s in view.fixed_stops)
    assert [s.stop_id for s in view.fixed_stops] == [
        stop.id for stop in two_segment_itinerary.stops
    ]

    assert len(view.segments) == 2
    assert view.segments[0].segment_id == seg1
    assert view.segments[0].message == ""
    exp1 = view.segments[0].experiences[0]
    assert exp1.item_type == "optional_experience"
    assert exp1.title == "Wine Tasting"
    assert exp1.short_description == "Local cellar visit."
    assert exp1.latitude == 43.09
    assert exp1.longitude == 12.50
    assert exp1.operator_id == operator.id
    assert exp1.price_type is PriceType.PAID
    assert exp1.price == Decimal("25.00")
    assert exp1.price_display == "25.00 EUR per person"

    assert view.segments[1].segment_id == seg2
    assert view.segments[1].message == ""
    exp2 = view.segments[1].experiences[0]
    assert exp2.item_type == "optional_experience"
    assert exp2.price_type is PriceType.FREE
    assert exp2.price == Decimal("0.00")
    assert exp2.price_display == "Free"


def test_ac02_long_description_is_shortened(
    editor, operator, repo, two_segment_itinerary
):
    it_id = two_segment_itinerary.id
    seg1 = f"{two_segment_itinerary.stops[0].id}>{two_segment_itinerary.stops[1].id}"
    long_desc = "Guided visit through historic cellars and vineyards " * 5

    proposal = propose_experience(
        operator, repo, it_id, seg1, "Cellar Walk", long_desc,
        43.09, 12.50, PriceType.FREE, None,
    )
    approve_proposal(editor, repo, it_id, proposal.id)

    exp = get_available_experiences(repo, it_id).segments[0].experiences[0]
    assert len(exp.short_description) <= 120
    assert exp.short_description.endswith("...")
    assert exp.description == long_desc.strip()


def test_ac03_pending_rejected_withdrawn_are_excluded(
    editor, operator, repo, two_segment_itinerary
):
    it_id = two_segment_itinerary.id
    seg1 = f"{two_segment_itinerary.stops[0].id}>{two_segment_itinerary.stops[1].id}"

    propose_experience(
        operator, repo, it_id, seg1, "Pending Exp", "Pending desc",
        43.09, 12.50, PriceType.FREE, None,
    )
    rejected = propose_experience(
        operator, repo, it_id, seg1, "Rejected Exp", "Rejected desc",
        43.09, 12.50, PriceType.FREE, None,
    )
    withdrawn = propose_experience(
        operator, repo, it_id, seg1, "Withdrawn Exp", "Withdrawn desc",
        43.09, 12.50, PriceType.FREE, None,
    )
    reject_proposal(editor, repo, it_id, rejected.id, "Not suitable")
    withdrawn.status = ProposalStatus.WITHDRAWN
    repo.save_proposal(withdrawn)

    view = get_available_experiences(repo, it_id)
    assert view.segments[0].experiences == ()
    assert view.segments[0].message == NO_EXPERIENCES_MESSAGE


def test_ac05_segment_without_experiences_is_browsable_with_message(
    editor, operator, repo, two_segment_itinerary
):
    it_id = two_segment_itinerary.id
    seg1 = f"{two_segment_itinerary.stops[0].id}>{two_segment_itinerary.stops[1].id}"

    p1 = propose_experience(
        operator, repo, it_id, seg1, "Wine Tasting", "Cellar visit.",
        43.09, 12.50, PriceType.FREE, None,
    )
    approve_proposal(editor, repo, it_id, p1.id)

    view = get_available_experiences(repo, it_id)
    assert len(view.segments[0].experiences) == 1
    assert view.segments[0].message == ""

    assert view.segments[1].experiences == ()
    assert view.segments[1].message == NO_EXPERIENCES_MESSAGE


def test_closed_participation_still_shows_approved_experiences(
    editor, operator, repo, two_segment_itinerary
):
    it_id = two_segment_itinerary.id
    seg1 = f"{two_segment_itinerary.stops[0].id}>{two_segment_itinerary.stops[1].id}"

    p1 = propose_experience(
        operator, repo, it_id, seg1, "Museum Visit", "Curated tour.",
        43.09, 12.50, PriceType.PAID, Decimal("12.00"),
    )
    approve_proposal(editor, repo, it_id, p1.id)

    two_segment_itinerary.participation = ParticipationStatus.CLOSED
    repo.save(two_segment_itinerary)

    view = get_available_experiences(repo, it_id)
    assert len(view.segments[0].experiences) == 1
    assert view.segments[0].experiences[0].id == p1.id


def test_draft_and_unknown_itinerary_raise_not_found(repo, open_itinerary):
    draft = copy.deepcopy(open_itinerary)
    draft.id = "ITN-DRAFT"
    draft.status = ItineraryStatus.DRAFT
    repo.save(draft)

    with pytest.raises(NotFoundError, match="not available"):
        get_available_experiences(repo, draft.id)

    with pytest.raises(NotFoundError, match="not available"):
        get_available_experiences(repo, "UNKNOWN")
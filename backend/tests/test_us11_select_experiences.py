"""Business logic tests for US11 - Select and deselect optional experiences."""

import copy
from decimal import Decimal

import pytest

from itinerary_system.errors import (
    InvalidStatusError,
    NotFoundError,
    PermissionDeniedError,
)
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
    get_personalization,
    get_selected_approved_proposals,
    select_experience,
)
from itinerary_system.us15_moderate_proposals import (
    approve_proposal,
    reject_proposal,
)
from test_us07_propose_experience import open_itinerary, operator


def _make_approved_experience(
    editor, operator, repo, itinerary, title="Wine Tasting", price=Decimal("20.00")
):
    seg_id = f"{itinerary.stops[0].id}>{itinerary.stops[1].id}"
    price_type = PriceType.FREE if price is None else PriceType.PAID
    proposal = propose_experience(
        operator, repo, itinerary.id, seg_id, title, "Guided experience.",
        43.10, 12.50, price_type, price,
    )
    return approve_proposal(editor, repo, itinerary.id, proposal.id)


def test_ac01_ac02_ac05_select_approved_experience(
    editor, operator, tourist, repo, open_itinerary
):
    exp = _make_approved_experience(editor, operator, repo, open_itinerary)

    initial = get_personalization(tourist, repo, open_itinerary.id)
    assert initial.selected_experience_ids == ()
    assert initial.segments[0].experiences[0].is_selected is False
    assert initial.segments[0].experiences[0].can_select is True
    assert initial.segments[0].experiences[0].can_deselect is False

    view = select_experience(tourist, repo, open_itinerary.id, exp.id)

    assert view.selected_experience_ids == (exp.id,)
    assert view.selected_count == 1
    seg_exp = view.segments[0].experiences[0]
    assert seg_exp.is_selected is True
    assert seg_exp.can_select is False
    assert seg_exp.can_deselect is True
    # AC05: no booking or payment is initiated
    assert view.booking_initiated is False
    assert view.payment_initiated is False

    # Persists on subsequent reads and is exposed for US12/US13/US18
    reloaded = get_personalization(tourist, repo, open_itinerary.id)
    assert reloaded.selected_experience_ids == (exp.id,)
    selected_proposals = get_selected_approved_proposals(
        tourist, repo, open_itinerary.id
    )
    assert [p.id for p in selected_proposals] == [exp.id]


def test_ac01_cannot_select_unapproved_or_other_itinerary_experience(
    editor, operator, tourist, repo, open_itinerary
):
    seg_id = f"{open_itinerary.stops[0].id}>{open_itinerary.stops[1].id}"

    pending = propose_experience(
        operator, repo, open_itinerary.id, seg_id, "Pending", "Desc",
        43.10, 12.50, PriceType.FREE, None,
    )
    rejected = propose_experience(
        operator, repo, open_itinerary.id, seg_id, "Rejected", "Desc",
        43.10, 12.50, PriceType.FREE, None,
    )
    reject_proposal(editor, repo, open_itinerary.id, rejected.id, "Not suitable")

    withdrawn = propose_experience(
        operator, repo, open_itinerary.id, seg_id, "Withdrawn", "Desc",
        43.10, 12.50, PriceType.FREE, None,
    )
    withdrawn.status = ProposalStatus.WITHDRAWN
    repo.save_proposal(withdrawn)

    for ineligible in (pending, rejected, withdrawn):
        with pytest.raises(InvalidStatusError, match="Only approved"):
            select_experience(tourist, repo, open_itinerary.id, ineligible.id)

    # Experience belonging to another published itinerary
    other_it = copy.deepcopy(open_itinerary)
    other_it.id = "ITN-OTHER"
    repo.save(other_it)
    other_exp = _make_approved_experience(
        editor, operator, repo, other_it, title="Other Route Exp"
    )
    with pytest.raises(NotFoundError, match="does not belong"):
        select_experience(tourist, repo, open_itinerary.id, other_exp.id)

    # Unknown experience
    with pytest.raises(NotFoundError):
        select_experience(tourist, repo, open_itinerary.id, "EXP-UNKNOWN")


def test_cannot_select_same_experience_twice(
    editor, operator, tourist, repo, open_itinerary
):
    exp = _make_approved_experience(editor, operator, repo, open_itinerary)
    select_experience(tourist, repo, open_itinerary.id, exp.id)

    with pytest.raises(InvalidStatusError, match="already selected"):
        select_experience(tourist, repo, open_itinerary.id, exp.id)


def test_ac03_deselect_removes_experience_from_personalization(
    editor, operator, tourist, repo, open_itinerary
):
    exp1 = _make_approved_experience(
        editor, operator, repo, open_itinerary, title="Exp 1"
    )
    exp2 = _make_approved_experience(
        editor, operator, repo, open_itinerary, title="Exp 2", price=None
    )

    select_experience(tourist, repo, open_itinerary.id, exp1.id)
    select_experience(tourist, repo, open_itinerary.id, exp2.id)

    after_deselect = deselect_experience(
        tourist, repo, open_itinerary.id, exp1.id
    )
    assert after_deselect.selected_experience_ids == (exp2.id,)
    assert after_deselect.selected_count == 1
    by_id = {e.id: e for e in after_deselect.segments[0].experiences}
    assert by_id[exp1.id].is_selected is False
    assert by_id[exp1.id].can_deselect is False
    assert by_id[exp2.id].is_selected is True

    with pytest.raises(InvalidStatusError, match="not currently selected"):
        deselect_experience(tourist, repo, open_itinerary.id, exp1.id)


def test_ac04_fixed_stops_and_original_itinerary_remain_unchanged(
    editor, operator, tourist, repo, open_itinerary
):
    original_snapshot = repo.get(open_itinerary.id)
    original_stop_ids = [s.id for s in original_snapshot.stops]

    exp1 = _make_approved_experience(
        editor, operator, repo, open_itinerary, title="Exp 1"
    )
    exp2 = _make_approved_experience(
        editor, operator, repo, open_itinerary, title="Exp 2"
    )

    v1 = select_experience(tourist, repo, open_itinerary.id, exp1.id)
    v2 = select_experience(tourist, repo, open_itinerary.id, exp2.id)
    v3 = deselect_experience(tourist, repo, open_itinerary.id, exp1.id)

    for view in (v1, v2, v3):
        assert [s.stop_id for s in view.fixed_stops] == original_stop_ids
        assert [s.position for s in view.fixed_stops] == [1, 2]
        assert all(s.item_type == "fixed_stop" for s in view.fixed_stops)

    after_itinerary = repo.get(open_itinerary.id)
    assert after_itinerary == original_snapshot


def test_withdrawn_selected_experience_is_excluded_from_active_selection(
    editor, operator, tourist, repo, open_itinerary
):
    exp = _make_approved_experience(editor, operator, repo, open_itinerary)
    select_experience(tourist, repo, open_itinerary.id, exp.id)

    # Experience later becomes unavailable
    exp.status = ProposalStatus.WITHDRAWN
    repo.save_proposal(exp)

    view = get_personalization(tourist, repo, open_itinerary.id)
    assert view.selected_experience_ids == ()
    assert view.selected_count == 0
    assert get_selected_approved_proposals(tourist, repo, open_itinerary.id) == []


def test_personalizations_are_isolated_per_tourist(
    editor, operator, tourist, repo, open_itinerary
):
    other_tourist = User(id="tu-2", name="Clara", role=Role.TOURIST)
    exp = _make_approved_experience(editor, operator, repo, open_itinerary)

    select_experience(tourist, repo, open_itinerary.id, exp.id)

    other_view = get_personalization(other_tourist, repo, open_itinerary.id)
    assert other_view.selected_experience_ids == ()
    assert other_view.segments[0].experiences[0].is_selected is False


def test_draft_and_unknown_itinerary_raise_not_found(tourist, repo, open_itinerary):
    draft = copy.deepcopy(open_itinerary)
    draft.id = "ITN-DRAFT"
    draft.status = ItineraryStatus.DRAFT
    repo.save(draft)

    with pytest.raises(NotFoundError, match="not available"):
        get_personalization(tourist, repo, draft.id)
    with pytest.raises(NotFoundError, match="not available"):
        select_experience(tourist, repo, "UNKNOWN", "EXP-0001")


@pytest.mark.parametrize("role_fixture", ["editor", "operator", "logged_out_editor"])
def test_non_tourists_and_anonymous_cannot_personalize(
    request, role_fixture, repo, open_itinerary
):
    non_tourist = request.getfixturevalue(role_fixture)
    with pytest.raises(PermissionDeniedError):
        get_personalization(non_tourist, repo, open_itinerary.id)
    with pytest.raises(PermissionDeniedError):
        get_personalization(None, repo, open_itinerary.id)
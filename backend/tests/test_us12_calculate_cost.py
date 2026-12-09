"""Business logic tests for US12 - Calculate the total cost of selected experiences."""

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
from itinerary_system.us12_calculate_cost import (
    COST_SCOPE_NOTE,
    CURRENCY,
    PRICE_UNIT,
    calculate_selected_experiences_cost,
)
from itinerary_system.us15_moderate_proposals import approve_proposal
from test_us07_propose_experience import open_itinerary, operator


def _make_approved_experience(
    editor, operator, repo, itinerary, title, price_type, price
):
    seg_id = f"{itinerary.stops[0].id}>{itinerary.stops[1].id}"
    proposal = propose_experience(
        operator,
        repo,
        itinerary.id,
        seg_id,
        title,
        "Guided experience.",
        43.10,
        12.50,
        price_type,
        price,
    )
    return approve_proposal(editor, repo, itinerary.id, proposal.id)


def test_ac05_ac06_empty_selection_returns_zero_euros_qualified_per_person(
    tourist, repo, open_itinerary
):
    cost = calculate_selected_experiences_cost(tourist, repo, open_itinerary.id)

    assert cost.total_cost == Decimal("0.00")
    assert str(cost.total_cost) == "0.00"
    assert cost.currency == CURRENCY == "EUR"
    assert cost.price_unit == PRICE_UNIT == "per person"
    assert cost.total_cost_display == "0.00 EUR per person"
    assert cost.cost_scope_note == COST_SCOPE_NOTE
    assert "one person" in cost.cost_scope_note.lower()
    assert cost.includes_trip_expenses is False
    assert cost.booking_initiated is False
    assert cost.payment_initiated is False
    assert cost.selected_count == 0
    assert cost.paid_count == 0
    assert cost.free_count == 0
    assert cost.items == ()


def test_ac01_ac02_ac03_select_and_deselect_paid_experiences_excludes_unselected(
    editor, operator, tourist, repo, open_itinerary
):
    exp1 = _make_approved_experience(
        editor, operator, repo, open_itinerary,
        "Wine Tasting", PriceType.PAID, Decimal("15.50"),
    )
    exp2 = _make_approved_experience(
        editor, operator, repo, open_itinerary,
        "Cheese Workshop", PriceType.PAID, Decimal("24.50"),
    )
    # Unselected approved experience must not be included (AC01)
    _make_approved_experience(
        editor, operator, repo, open_itinerary,
        "Unselected VIP Tour", PriceType.PAID, Decimal("99.99"),
    )

    # AC02: select first paid experience
    select_experience(tourist, repo, open_itinerary.id, exp1.id)
    c1 = calculate_selected_experiences_cost(tourist, repo, open_itinerary.id)
    assert c1.total_cost == Decimal("15.50")
    assert c1.total_cost_display == "15.50 EUR per person"
    assert c1.selected_count == 1
    assert c1.paid_count == 1

    # AC01 & AC02: select second paid experience -> sum increases by its price
    select_experience(tourist, repo, open_itinerary.id, exp2.id)
    c2 = calculate_selected_experiences_cost(tourist, repo, open_itinerary.id)
    assert c2.total_cost == Decimal("40.00")
    assert str(c2.total_cost) == "40.00"
    assert c2.total_cost_display == "40.00 EUR per person"
    assert c2.selected_count == 2
    assert c2.paid_count == 2
    assert [item.experience_id for item in c2.items] == [exp1.id, exp2.id]

    # AC03: deselect first paid experience -> total decreases by its price
    deselect_experience(tourist, repo, open_itinerary.id, exp1.id)
    c3 = calculate_selected_experiences_cost(tourist, repo, open_itinerary.id)
    assert c3.total_cost == Decimal("24.50")
    assert c3.total_cost_display == "24.50 EUR per person"
    assert c3.selected_count == 1

    # AC05: deselect all -> back to 0.00 EUR
    deselect_experience(tourist, repo, open_itinerary.id, exp2.id)
    c4 = calculate_selected_experiences_cost(tourist, repo, open_itinerary.id)
    assert c4.total_cost == Decimal("0.00")
    assert c4.total_cost_display == "0.00 EUR per person"
    assert c4.selected_count == 0


def test_ac04_free_experiences_contribute_zero(
    editor, operator, tourist, repo, open_itinerary
):
    free_exp = _make_approved_experience(
        editor, operator, repo, open_itinerary,
        "Free City Walk", PriceType.FREE, None,
    )
    paid_exp = _make_approved_experience(
        editor, operator, repo, open_itinerary,
        "Museum Entry", PriceType.PAID, Decimal("12.00"),
    )

    select_experience(tourist, repo, open_itinerary.id, free_exp.id)
    c1 = calculate_selected_experiences_cost(tourist, repo, open_itinerary.id)
    assert c1.total_cost == Decimal("0.00")
    assert c1.total_cost_display == "0.00 EUR per person"
    assert c1.selected_count == 1
    assert c1.free_count == 1
    assert c1.paid_count == 0
    assert c1.items[0].price == Decimal("0.00")
    assert c1.items[0].price_display == "Free"

    select_experience(tourist, repo, open_itinerary.id, paid_exp.id)
    c2 = calculate_selected_experiences_cost(tourist, repo, open_itinerary.id)
    assert c2.total_cost == Decimal("12.00")
    assert c2.free_count == 1
    assert c2.paid_count == 1


def test_monetary_precision_with_cents_and_whole_numbers(
    editor, operator, tourist, repo, open_itinerary
):
    exp1 = _make_approved_experience(
        editor, operator, repo, open_itinerary,
        "Exp A", PriceType.PAID, Decimal("0.01"),
    )
    exp2 = _make_approved_experience(
        editor, operator, repo, open_itinerary,
        "Exp B", PriceType.PAID, Decimal("15.5"),
    )
    exp3 = _make_approved_experience(
        editor, operator, repo, open_itinerary,
        "Exp C", PriceType.PAID, Decimal("100"),
    )

    for exp in (exp1, exp2, exp3):
        select_experience(tourist, repo, open_itinerary.id, exp.id)

    cost = calculate_selected_experiences_cost(tourist, repo, open_itinerary.id)
    assert cost.total_cost == Decimal("115.51")
    assert cost.total_cost_display == "115.51 EUR per person"


def test_dynamic_price_change_and_withdrawal_update_total(
    editor, operator, tourist, repo, open_itinerary
):
    exp = _make_approved_experience(
        editor, operator, repo, open_itinerary,
        "Cellar Tour", PriceType.PAID, Decimal("20.00"),
    )
    select_experience(tourist, repo, open_itinerary.id, exp.id)
    assert (
        calculate_selected_experiences_cost(
            tourist, repo, open_itinerary.id
        ).total_cost
        == Decimal("20.00")
    )

    # Price updated during personalization -> reflected immediately
    exp.price = Decimal("27.50")
    repo.save_proposal(exp)
    assert (
        calculate_selected_experiences_cost(
            tourist, repo, open_itinerary.id
        ).total_cost
        == Decimal("27.50")
    )

    # Withdrawn experience -> excluded from total
    exp.status = ProposalStatus.WITHDRAWN
    repo.save_proposal(exp)
    after_withdraw = calculate_selected_experiences_cost(
        tourist, repo, open_itinerary.id
    )
    assert after_withdraw.total_cost == Decimal("0.00")
    assert after_withdraw.selected_count == 0


def test_cost_is_isolated_per_tourist(
    editor, operator, tourist, repo, open_itinerary
):
    other_tourist = User(id="tu-2", name="Clara", role=Role.TOURIST)
    exp = _make_approved_experience(
        editor, operator, repo, open_itinerary,
        "Boat Ride", PriceType.PAID, Decimal("35.00"),
    )
    select_experience(tourist, repo, open_itinerary.id, exp.id)

    assert (
        calculate_selected_experiences_cost(
            tourist, repo, open_itinerary.id
        ).total_cost
        == Decimal("35.00")
    )
    assert (
        calculate_selected_experiences_cost(
            other_tourist, repo, open_itinerary.id
        ).total_cost
        == Decimal("0.00")
    )


def test_draft_and_unknown_itinerary_raise_not_found(tourist, repo, open_itinerary):
    draft = copy.deepcopy(open_itinerary)
    draft.id = "ITN-DRAFT"
    draft.status = ItineraryStatus.DRAFT
    repo.save(draft)

    with pytest.raises(NotFoundError, match="not available"):
        calculate_selected_experiences_cost(tourist, repo, draft.id)
    with pytest.raises(NotFoundError, match="not available"):
        calculate_selected_experiences_cost(tourist, repo, "UNKNOWN")


@pytest.mark.parametrize("role_fixture", ["editor", "operator", "logged_out_editor"])
def test_non_tourists_and_anonymous_cannot_view_cost(
    request, role_fixture, repo, open_itinerary
):
    non_tourist = request.getfixturevalue(role_fixture)
    with pytest.raises(PermissionDeniedError):
        calculate_selected_experiences_cost(non_tourist, repo, open_itinerary.id)
    with pytest.raises(PermissionDeniedError):
        calculate_selected_experiences_cost(None, repo, open_itinerary.id)
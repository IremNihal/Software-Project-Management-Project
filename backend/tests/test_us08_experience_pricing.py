"""US08 - Free and paid experience pricing tests."""

from decimal import Decimal

import pytest

from itinerary_system.errors import ValidationError
from itinerary_system.models import PriceType
from itinerary_system.us07_propose_experience import propose_experience

from test_us07_propose_experience import (
    operator,
    open_itinerary,
    proposal_data,
)


# AC01 / AC02 - Free experience without an amount.
def test_free_without_price(operator, repo, proposal_data):
    proposal_data["price_type"] = PriceType.FREE
    proposal_data.pop("price")

    proposal = propose_experience(
        operator, repo, **proposal_data
    )

    assert proposal.price_type is PriceType.FREE
    assert proposal.price == Decimal("0.00")
    assert repo.get_proposal(proposal.id).price == Decimal("0.00")


# AC02 - Explicit zero price.
def test_free_with_zero_price(operator, repo, proposal_data):
    proposal_data["price_type"] = PriceType.FREE
    proposal_data["price"] = Decimal("0")

    proposal = propose_experience(
        operator, repo, **proposal_data
    )

    assert proposal.price == Decimal("0.00")


# AC02 - Reject inconsistent free pricing.
@pytest.mark.parametrize("price", ["10.00", "-5.00"])
def test_free_with_nonzero_price(
    operator, repo, proposal_data, price
):
    proposal_data["price_type"] = PriceType.FREE
    proposal_data["price"] = Decimal(price)

    with pytest.raises(ValidationError):
        propose_experience(operator, repo, **proposal_data)

    assert repo.count_proposals() == 0


# AC01 / AC03 - Valid paid experience.
@pytest.mark.parametrize("price", ["0.01", "15.50", "100.00"])
def test_valid_paid_price(
    operator, repo, proposal_data, price
):
    proposal_data["price_type"] = PriceType.PAID
    proposal_data["price"] = Decimal(price)

    proposal = propose_experience(
        operator, repo, **proposal_data
    )

    assert proposal.price_type is PriceType.PAID
    assert proposal.price == Decimal(price)
    assert repo.get_proposal(proposal.id).price == Decimal(price)


# AC03 / AC04 - Invalid paid prices.
@pytest.mark.parametrize(
    "price",
    [
        Decimal("0"),
        Decimal("-10"),
        None,
        "invalid",
        Decimal("NaN"),
        Decimal("Infinity"),
        Decimal("-Infinity"),
    ],
)
def test_invalid_paid_price(
    operator, repo, proposal_data, price
):
    proposal_data["price_type"] = PriceType.PAID
    proposal_data["price"] = price

    with pytest.raises(ValidationError):
        propose_experience(operator, repo, **proposal_data)

    assert repo.count_proposals() == 0


# AC04 - Missing paid price.
def test_paid_without_price(operator, repo, proposal_data):
    proposal_data["price_type"] = PriceType.PAID
    proposal_data.pop("price")

    with pytest.raises(ValidationError):
        propose_experience(operator, repo, **proposal_data)

    assert repo.count_proposals() == 0


# AC01 - Invalid price type.
def test_invalid_price_type(operator, repo, proposal_data):
    proposal_data["price_type"] = "invalid"

    with pytest.raises(ValidationError):
        propose_experience(operator, repo, **proposal_data)

    assert repo.count_proposals() == 0
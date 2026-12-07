from decimal import Decimal

import pytest

from itinerary_system.errors import (
    InvalidStatusError,
    PermissionDeniedError,
    ValidationError,
)
from itinerary_system.models import (
    ItineraryStatus,
    ParticipationStatus,
    PriceType,
    ProposalStatus,
    Role,
    Stop,
    User,
)
from itinerary_system.us03_order_stops import compute_segments
from itinerary_system.us07_propose_experience import propose_experience


@pytest.fixture
def operator():
    return User("op-1", "Operator", Role.OPERATOR)


@pytest.fixture
def open_itinerary(repo, draft):
    draft.stops = [
        Stop("s-1", "Stop A", "First place", 43.1, 13.1),
        Stop("s-2", "Stop B", "Second place", 43.2, 13.2),
    ]
    draft.status = ItineraryStatus.PUBLISHED
    draft.participation = ParticipationStatus.OPEN
    repo.save(draft)
    return draft


@pytest.fixture
def proposal_data(open_itinerary):
    return {
        "itinerary_id": open_itinerary.id,
        "segment_id": compute_segments(open_itinerary)[0].id,
        "title": "Guided cultural tour",
        "description": "A guided visit to historical landmarks.",
        "latitude": 43.15,
        "longitude": 13.15,
        "price_type": PriceType.PAID,
        "price": Decimal("15.00"),
    }


def test_valid_proposal(operator, repo, proposal_data):
    proposal = propose_experience(
        operator, repo, **proposal_data
    )

    assert proposal.status is ProposalStatus.PENDING
    assert proposal.operator_id == operator.id
    assert proposal.segment_id == proposal_data["segment_id"]
    assert proposal.itinerary_id == proposal_data["itinerary_id"]
    assert repo.count_proposals() == 1
    assert repo.get_proposal(proposal.id) == proposal


def test_unique_proposal_ids(operator, repo, proposal_data):
    first = propose_experience(operator, repo, **proposal_data)
    second = propose_experience(operator, repo, **proposal_data)

    assert first.id != second.id
    assert repo.count_proposals() == 2


def test_closed_itinerary(
    operator, repo, open_itinerary, proposal_data
):
    open_itinerary.participation = ParticipationStatus.CLOSED
    repo.save(open_itinerary)

    with pytest.raises(InvalidStatusError):
        propose_experience(operator, repo, **proposal_data)

    assert repo.count_proposals() == 0


def test_draft_itinerary(
    operator, repo, open_itinerary, proposal_data
):
    open_itinerary.status = ItineraryStatus.DRAFT
    repo.save(open_itinerary)

    with pytest.raises(InvalidStatusError):
        propose_experience(operator, repo, **proposal_data)

    assert repo.count_proposals() == 0


@pytest.mark.parametrize(
    "role", [Role.EDITOR, Role.TOURIST]
)
def test_wrong_role(repo, proposal_data, role):
    user = User("other-1", "Other user", role)

    with pytest.raises(PermissionDeniedError):
        propose_experience(user, repo, **proposal_data)

    assert repo.count_proposals() == 0


def test_unauthenticated_operator(repo, proposal_data):
    user = User("op-2", "Operator", Role.OPERATOR, False)

    with pytest.raises(PermissionDeniedError):
        propose_experience(user, repo, **proposal_data)

    assert repo.count_proposals() == 0


def test_anonymous_user(repo, proposal_data):
    with pytest.raises(PermissionDeniedError):
        propose_experience(None, repo, **proposal_data)

    assert repo.count_proposals() == 0


@pytest.mark.parametrize(
    "field, value",
    [
        ("title", ""),
        ("title", "   "),
        ("description", ""),
        ("description", "   "),
        ("segment_id", "invalid-segment"),
        ("latitude", 91),
        ("latitude", -91),
        ("longitude", 181),
        ("longitude", -181),
        ("price", Decimal("-10")),
        ("price", Decimal("0")),
        ("price", "invalid"),
        ("price", None),
        ("price_type", "invalid"),
    ],
)
def test_invalid_proposal(
    operator, repo, proposal_data, field, value
):
    proposal_data[field] = value

    with pytest.raises(ValidationError):
        propose_experience(operator, repo, **proposal_data)

    assert repo.count_proposals() == 0


def test_free_experience(operator, repo, proposal_data):
    proposal_data["price_type"] = PriceType.FREE
    proposal_data["price"] = Decimal("0")

    proposal = propose_experience(
        operator, repo, **proposal_data
    )

    assert proposal.price_type is PriceType.FREE
    assert proposal.price == Decimal("0")


def test_free_experience_with_nonzero_price(
    operator, repo, proposal_data
):
    proposal_data["price_type"] = PriceType.FREE
    proposal_data["price"] = Decimal("10")

    with pytest.raises(ValidationError):
        propose_experience(operator, repo, **proposal_data)

    assert repo.count_proposals() == 0
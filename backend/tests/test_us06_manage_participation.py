"""Business logic tests for US06 - Manage participation."""

import pytest

from itinerary_system.errors import (
    InvalidStatusError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)
from itinerary_system.models import (
    ItineraryStatus,
    ParticipationStatus,
    Role,
    Stop,
    User,
)
from itinerary_system.us06_manage_participation import (
    set_participation_status,
)


@pytest.fixture
def published(repo, draft):
    """A saved published itinerary with two fixed stops."""
    draft.stops = [
        Stop("s-1", "Stop A", "First place", 43.1, 13.1),
        Stop("s-2", "Stop B", "Second place", 43.2, 13.2),
    ]
    draft.status = ItineraryStatus.PUBLISHED
    repo.save(draft)
    return draft


def test_ac01_editor_can_open_participation(repo, editor, published):
    result = set_participation_status(
        editor, repo, published.id, ParticipationStatus.OPEN
    )

    assert result.participation is ParticipationStatus.OPEN
    assert repo.get(published.id).participation is ParticipationStatus.OPEN


def test_editor_can_close_participation(repo, editor, published):
    set_participation_status(
        editor, repo, published.id, ParticipationStatus.OPEN
    )

    result = set_participation_status(
        editor, repo, published.id, ParticipationStatus.CLOSED
    )

    assert result.participation is ParticipationStatus.CLOSED
    assert repo.get(published.id).participation is ParticipationStatus.CLOSED


def test_editor_can_reopen_participation(repo, editor, published):
    for status in [
        ParticipationStatus.OPEN,
        ParticipationStatus.CLOSED,
        ParticipationStatus.OPEN,
    ]:
        set_participation_status(editor, repo, published.id, status)

    assert repo.get(published.id).participation is ParticipationStatus.OPEN


def test_ac04_publication_status_remains_unchanged(repo, editor, published):
    for status in [
        ParticipationStatus.OPEN,
        ParticipationStatus.CLOSED,
    ]:
        result = set_participation_status(
            editor, repo, published.id, status
        )

        assert result.status is ItineraryStatus.PUBLISHED
        assert repo.get(published.id).status is ItineraryStatus.PUBLISHED


def test_ac05_other_editor_cannot_change_participation(
    repo, other_editor, published
):
    with pytest.raises(PermissionDeniedError):
        set_participation_status(
            other_editor, repo, published.id, ParticipationStatus.OPEN
        )

    assert repo.get(published.id).participation is ParticipationStatus.CLOSED


def test_ac05_tourist_cannot_change_participation(
    repo, tourist, published
):
    with pytest.raises(PermissionDeniedError):
        set_participation_status(
            tourist, repo, published.id, ParticipationStatus.OPEN
        )


def test_ac05_operator_cannot_change_participation(repo, published):
    operator = User(id="op-1", name="Operator", role=Role.OPERATOR)

    with pytest.raises(PermissionDeniedError):
        set_participation_status(
            operator, repo, published.id, ParticipationStatus.OPEN
        )


def test_ac05_logged_out_editor_cannot_change_participation(
    repo, logged_out_editor, published
):
    with pytest.raises(PermissionDeniedError):
        set_participation_status(
            logged_out_editor, repo, published.id, ParticipationStatus.OPEN
        )


def test_ac05_anonymous_user_cannot_change_participation(repo, published):
    with pytest.raises(PermissionDeniedError):
        set_participation_status(
            None, repo, published.id, ParticipationStatus.OPEN
        )


def test_draft_itinerary_cannot_open_participation(repo, editor, draft):
    with pytest.raises(InvalidStatusError):
        set_participation_status(
            editor, repo, draft.id, ParticipationStatus.OPEN
        )

    assert repo.get(draft.id).participation is ParticipationStatus.CLOSED


def test_unknown_itinerary_is_rejected(repo, editor):
    with pytest.raises(NotFoundError):
        set_participation_status(
            editor, repo, "unknown", ParticipationStatus.OPEN
        )


def test_invalid_participation_status_is_rejected(repo, editor, published):
    with pytest.raises(ValidationError):
        set_participation_status(
            editor, repo, published.id, "Invalid"
        )

    assert repo.get(published.id).participation is ParticipationStatus.CLOSED


def test_participation_change_preserves_fixed_stops(repo, editor, published):
    original_stops = published.stops.copy()

    result = set_participation_status(
        editor, repo, published.id, ParticipationStatus.OPEN
    )

    assert result.stops == original_stops
    assert repo.get(published.id).stops == original_stops
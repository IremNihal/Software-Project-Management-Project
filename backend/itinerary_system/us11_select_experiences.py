"""US11 - Select and deselect optional experiences for a published itinerary.

Acceptance conditions:
  AC01  The tourist can select only approved experiences available for the
        itinerary being viewed.
  AC02  A selected experience is visually recognizable (is_selected=True,
        can_deselect=True) and can be deselected.
  AC03  Deselection removes the experience from the current personalization.
  AC04  The order and presence of fixed stops remain unchanged.
  AC05  Selecting an experience does not initiate a booking or a payment.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from .errors import InvalidStatusError, NotFoundError
from .models import (
    ExperienceProposal,
    Itinerary,
    ItineraryPersonalization,
    ItineraryStatus,
    PriceType,
    ProposalStatus,
    User,
    now_utc,
)
from .permissions import require_authenticated_tourist
from .repository import ItineraryRepository
from .us05_browse_itineraries import NOT_AVAILABLE_MESSAGE
from .us17_view_experiences import FixedStopView, get_available_experiences


@dataclass(frozen=True)
class SelectableExperienceView:
    item_type: str
    id: str
    segment_id: str
    title: str
    short_description: str
    description: str
    latitude: float
    longitude: float
    operator_id: str
    price_type: PriceType
    price: Decimal
    currency: str
    price_unit: str
    price_display: str
    is_selected: bool
    can_select: bool
    can_deselect: bool


@dataclass(frozen=True)
class PersonalizationSegmentView:
    segment_id: str
    position: int
    from_stop_id: str
    from_stop_name: str
    to_stop_id: str
    to_stop_name: str
    distance_km: float
    experiences: tuple[SelectableExperienceView, ...]
    message: str


@dataclass(frozen=True)
class PersonalizationView:
    tourist_id: str
    itinerary_id: str
    title: str
    theme: str
    description: str
    geographic_area: str
    fixed_stops: tuple[FixedStopView, ...]
    segments: tuple[PersonalizationSegmentView, ...]
    selected_experience_ids: tuple[str, ...]
    selected_experiences: tuple[SelectableExperienceView, ...]
    selected_count: int
    booking_initiated: bool = False
    payment_initiated: bool = False


def _get_published_itinerary(
    repo: ItineraryRepository, itinerary_id: str
) -> Itinerary:
    try:
        itinerary = repo.get(itinerary_id)
    except NotFoundError:
        raise NotFoundError(NOT_AVAILABLE_MESSAGE) from None

    if itinerary.status is not ItineraryStatus.PUBLISHED:
        raise NotFoundError(NOT_AVAILABLE_MESSAGE)

    return itinerary


def _build_personalization_view(
    tourist: User,
    repo: ItineraryRepository,
    itinerary_id: str,
    personalization: ItineraryPersonalization | None,
) -> PersonalizationView:
    available_view = get_available_experiences(repo, itinerary_id)

    raw_selected_ids = (
        personalization.selected_experience_ids
        if personalization is not None
        else []
    )
    available_ids = {
        exp.id
        for seg in available_view.segments
        for exp in seg.experiences
    }

    # Automatically exclude experiences that are no longer Approved/available.
    active_selected_ids = tuple(
        exp_id for exp_id in raw_selected_ids if exp_id in available_ids
    )
    selected_set = set(active_selected_ids)

    selectable_by_id: dict[str, SelectableExperienceView] = {}
    segments: list[PersonalizationSegmentView] = []

    for seg in available_view.segments:
        seg_experiences: list[SelectableExperienceView] = []
        for exp in seg.experiences:
            is_selected = exp.id in selected_set
            item = SelectableExperienceView(
                item_type=exp.item_type,
                id=exp.id,
                segment_id=exp.segment_id,
                title=exp.title,
                short_description=exp.short_description,
                description=exp.description,
                latitude=exp.latitude,
                longitude=exp.longitude,
                operator_id=exp.operator_id,
                price_type=exp.price_type,
                price=exp.price,
                currency=exp.currency,
                price_unit=exp.price_unit,
                price_display=exp.price_display,
                is_selected=is_selected,
                can_select=not is_selected,
                can_deselect=is_selected,
            )
            selectable_by_id[exp.id] = item
            seg_experiences.append(item)

        segments.append(
            PersonalizationSegmentView(
                segment_id=seg.segment_id,
                position=seg.position,
                from_stop_id=seg.from_stop_id,
                from_stop_name=seg.from_stop_name,
                to_stop_id=seg.to_stop_id,
                to_stop_name=seg.to_stop_name,
                distance_km=seg.distance_km,
                experiences=tuple(seg_experiences),
                message=seg.message,
            )
        )

    selected_experiences = tuple(
        selectable_by_id[exp_id] for exp_id in active_selected_ids
    )

    return PersonalizationView(
        tourist_id=tourist.id,
        itinerary_id=available_view.itinerary_id,
        title=available_view.title,
        theme=available_view.theme,
        description=available_view.description,
        geographic_area=available_view.geographic_area,
        fixed_stops=available_view.fixed_stops,
        segments=tuple(segments),
        selected_experience_ids=active_selected_ids,
        selected_experiences=selected_experiences,
        selected_count=len(active_selected_ids),
        booking_initiated=False,
        payment_initiated=False,
    )


def get_selected_approved_proposals(
    tourist: User | None,
    repo: ItineraryRepository,
    itinerary_id: str,
) -> list[ExperienceProposal]:
    """Return currently selected Approved proposals for US12, US13, and US18."""
    require_authenticated_tourist(tourist)
    _get_published_itinerary(repo, itinerary_id)

    personalization = repo.get_personalization(tourist.id, itinerary_id)
    if personalization is None:
        return []

    proposals_by_id = {
        p.id: p
        for p in repo.find_proposals_by_itinerary(itinerary_id)
        if p.status is ProposalStatus.APPROVED
    }
    return [
        proposals_by_id[exp_id]
        for exp_id in personalization.selected_experience_ids
        if exp_id in proposals_by_id
    ]


def get_personalization(
    tourist: User | None,
    repo: ItineraryRepository,
    itinerary_id: str,
) -> PersonalizationView:
    """View a published itinerary together with the tourist's current selections."""
    require_authenticated_tourist(tourist)
    _get_published_itinerary(repo, itinerary_id)
    personalization = repo.get_personalization(tourist.id, itinerary_id)
    return _build_personalization_view(tourist, repo, itinerary_id, personalization)


def select_experience(
    tourist: User | None,
    repo: ItineraryRepository,
    itinerary_id: str,
    experience_id: str,
) -> PersonalizationView:
    """Add an approved optional experience from this itinerary to the personalization."""
    require_authenticated_tourist(tourist)
    _get_published_itinerary(repo, itinerary_id)

    proposal = repo.get_proposal(experience_id)
    if proposal.itinerary_id != itinerary_id:
        raise NotFoundError(
            f"Experience '{experience_id}' does not belong to itinerary '{itinerary_id}'."
        )

    if proposal.status is not ProposalStatus.APPROVED:
        raise InvalidStatusError("Only approved experiences can be selected.")

    personalization = repo.get_personalization(tourist.id, itinerary_id)
    if personalization is None:
        personalization = ItineraryPersonalization(
            tourist_id=tourist.id,
            itinerary_id=itinerary_id,
        )

    if experience_id in personalization.selected_experience_ids:
        raise InvalidStatusError(
            f"Experience '{experience_id}' is already selected."
        )

    personalization.selected_experience_ids.append(experience_id)
    personalization.updated_at = now_utc()
    repo.save_personalization(personalization)

    return _build_personalization_view(tourist, repo, itinerary_id, personalization)


def deselect_experience(
    tourist: User | None,
    repo: ItineraryRepository,
    itinerary_id: str,
    experience_id: str,
) -> PersonalizationView:
    """Remove a previously selected experience from the current personalization."""
    require_authenticated_tourist(tourist)
    _get_published_itinerary(repo, itinerary_id)

    personalization = repo.get_personalization(tourist.id, itinerary_id)
    if (
        personalization is None
        or experience_id not in personalization.selected_experience_ids
    ):
        raise InvalidStatusError(
            f"Experience '{experience_id}' is not currently selected."
        )

    personalization.selected_experience_ids.remove(experience_id)
    personalization.updated_at = now_utc()
    repo.save_personalization(personalization)

    return _build_personalization_view(tourist, repo, itinerary_id, personalization)
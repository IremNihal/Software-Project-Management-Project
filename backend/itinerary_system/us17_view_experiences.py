"""US17 - View available optional experiences along an itinerary's segments."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from .errors import NotFoundError
from .models import ItineraryStatus, PriceType, ProposalStatus
from .repository import ItineraryRepository
from .us03_order_stops import compute_segments
from .us05_browse_itineraries import NOT_AVAILABLE_MESSAGE, shorten

NO_EXPERIENCES_MESSAGE = "No optional experiences are available for this segment."


def _format_price(price_type: PriceType, price: Decimal) -> str:
    if price_type is PriceType.FREE:
        return "Free"
    return f"{price:.2f} EUR per person"


@dataclass(frozen=True)
class FixedStopView:
    item_type: str
    position: int
    stop_id: str
    name: str
    description: str
    latitude: float
    longitude: float


@dataclass(frozen=True)
class AvailableExperienceView:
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


@dataclass(frozen=True)
class SegmentExperiencesView:
    segment_id: str
    position: int
    from_stop_id: str
    from_stop_name: str
    to_stop_id: str
    to_stop_name: str
    distance_km: float
    experiences: tuple[AvailableExperienceView, ...]
    message: str


@dataclass(frozen=True)
class ItineraryExperiencesView:
    itinerary_id: str
    title: str
    theme: str
    description: str
    geographic_area: str
    fixed_stops: tuple[FixedStopView, ...]
    segments: tuple[SegmentExperiencesView, ...]


def get_available_experiences(
    repo: ItineraryRepository,
    itinerary_id: str,
) -> ItineraryExperiencesView:
    """Return a published itinerary's fixed stops and approved experiences per segment."""
    try:
        itinerary = repo.get(itinerary_id)
    except NotFoundError:
        raise NotFoundError(NOT_AVAILABLE_MESSAGE) from None

    if itinerary.status is not ItineraryStatus.PUBLISHED:
        raise NotFoundError(NOT_AVAILABLE_MESSAGE)

    fixed_stops = tuple(
        FixedStopView(
            item_type="fixed_stop",
            position=index,
            stop_id=stop.id,
            name=stop.name,
            description=stop.description,
            latitude=stop.latitude,
            longitude=stop.longitude,
        )
        for index, stop in enumerate(itinerary.stops, start=1)
    )

    proposals = sorted(
        repo.find_proposals_by_itinerary(itinerary_id),
        key=lambda p: (p.created_at, p.id),
    )

    approved_by_segment: dict[str, list[AvailableExperienceView]] = {}
    for proposal in proposals:
        if proposal.status is not ProposalStatus.APPROVED:
            continue
        approved_by_segment.setdefault(proposal.segment_id, []).append(
            AvailableExperienceView(
                item_type="optional_experience",
                id=proposal.id,
                segment_id=proposal.segment_id,
                title=proposal.title,
                short_description=shorten(proposal.description),
                description=proposal.description,
                latitude=proposal.latitude,
                longitude=proposal.longitude,
                operator_id=proposal.operator_id,
                price_type=proposal.price_type,
                price=proposal.price,
                currency="EUR",
                price_unit="per person",
                price_display=_format_price(proposal.price_type, proposal.price),
            )
        )

    segments_view = tuple(
        SegmentExperiencesView(
            segment_id=segment.id,
            position=segment.position,
            from_stop_id=segment.from_stop_id,
            from_stop_name=segment.from_stop_name,
            to_stop_id=segment.to_stop_id,
            to_stop_name=segment.to_stop_name,
            distance_km=segment.distance_km,
            experiences=tuple(approved_by_segment.get(segment.id, ())),
            message="" if approved_by_segment.get(segment.id) else NO_EXPERIENCES_MESSAGE,
        )
        for segment in compute_segments(itinerary)
    )

    return ItineraryExperiencesView(
        itinerary_id=itinerary.id,
        title=itinerary.title,
        theme=itinerary.theme,
        description=itinerary.description,
        geographic_area=itinerary.geographic_area,
        fixed_stops=fixed_stops,
        segments=segments_view,
    )
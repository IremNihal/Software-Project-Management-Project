"""Data models shared by all Sprint 1 user stories.

The classes in this file only *hold* data. The rules (who may do what,
which values are valid) live in the usXX_*.py modules, one per user story.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from decimal import Decimal

def now_utc() -> datetime:
    """Return the current date and time (UTC)."""
    return datetime.now(timezone.utc)


class Role(Enum):
    """The kinds of users of the system."""

    EDITOR = "editor"
    OPERATOR = "operator"
    TOURIST = "tourist"


class ItineraryStatus(Enum):
    """Life cycle of an itinerary: Draft -> Published."""

    DRAFT = "Draft"
    PUBLISHED = "Published"


class ParticipationStatus(Enum):
    """Whether economic operators may propose experiences (used from US06 on).

    Every itinerary starts Closed. Publishing (US04) does NOT open it.
    """

    CLOSED = "Closed"
    OPEN = "Open"

class ProposalStatus(Enum):
    """Approval lifecycle of an experience proposal."""

    PENDING = "Pending approval"
    APPROVED = "Approved"
    REJECTED = "Rejected"
    WITHDRAWN = "Withdrawn"

class PriceType(Enum):
    """Whether an experience is free or paid."""

    FREE = "Free"
    PAID = "Paid"

@dataclass(frozen=True)
class User:
    """A person using the system.

    Registration and login are not part of Sprint 1 (missing story M3 in the
    iteration plan). A User with ``is_authenticated=True`` stands for a user
    who has logged in.
    """

    id: str
    name: str
    role: Role
    is_authenticated: bool = True


@dataclass
class Stop:
    """A fixed stop: a geolocated place of interest that is part of the route."""

    id: str
    name: str
    description: str
    latitude: float
    longitude: float


@dataclass
class Itinerary:
    """A thematic itinerary designed by an editor."""

    id: str
    title: str
    theme: str
    description: str
    geographic_area: str
    editor_id: str  # the responsible editor (US01 AC03)
    status: ItineraryStatus = ItineraryStatus.DRAFT
    participation: ParticipationStatus = ParticipationStatus.CLOSED
    stops: list[Stop] = field(default_factory=list)  # kept in visiting order
    created_at: datetime = field(default_factory=now_utc)
    updated_at: datetime = field(default_factory=now_utc)
    published_at: datetime | None = None

@dataclass
class ExperienceProposal:
    """An optional experience proposed by an economic operator."""

    id: str
    itinerary_id: str
    segment_id: str
    operator_id: str
    title: str
    description: str
    latitude: float
    longitude: float
    price_type: PriceType
    price: Decimal
    status: ProposalStatus = ProposalStatus.PENDING
    rejection_reason: str | None = None
    decided_by: str | None = None
    decided_at: datetime | None = None
    created_at: datetime = field(default_factory=now_utc)
    updated_at: datetime = field(default_factory=now_utc)

@dataclass
class ItineraryPersonalization:
    """A tourist's current selection of optional experiences for a published itinerary."""

    tourist_id: str
    itinerary_id: str
    selected_experience_ids: list[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=now_utc)
    updated_at: datetime = field(default_factory=now_utc)
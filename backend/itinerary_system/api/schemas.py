"""JSON shapes (answers) shared by several user stories."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from ..models import Itinerary, Stop


class StopOut(BaseModel):
    id: str
    name: str
    description: str
    latitude: float
    longitude: float

    @classmethod
    def from_stop(cls, stop: Stop) -> "StopOut":
        return cls(
            id=stop.id,
            name=stop.name,
            description=stop.description,
            latitude=stop.latitude,
            longitude=stop.longitude,
        )


class ItineraryOut(BaseModel):
    id: str
    title: str
    theme: str
    description: str
    geographic_area: str
    editor_id: str
    status: str
    participation: str
    stops: list[StopOut]
    created_at: datetime
    published_at: datetime | None

    @classmethod
    def from_itinerary(cls, itinerary: Itinerary) -> "ItineraryOut":
        return cls(
            id=itinerary.id,
            title=itinerary.title,
            theme=itinerary.theme,
            description=itinerary.description,
            geographic_area=itinerary.geographic_area,
            editor_id=itinerary.editor_id,
            status=itinerary.status.value,
            participation=itinerary.participation.value,
            stops=[StopOut.from_stop(stop) for stop in itinerary.stops],
            created_at=itinerary.created_at,
            published_at=itinerary.published_at,
        )

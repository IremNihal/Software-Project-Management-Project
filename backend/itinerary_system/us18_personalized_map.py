"""US18 - Visualize the personalized itinerary on a map.

Acceptance conditions:
  AC01  The map shows all of the itinerary's fixed stops, in route order.
  AC02  The map highlights selected optional experiences, graphically
        distinguishing them from fixed stops.
  AC03  Unselected experiences are not highlighted as part of the
        personalized route.
  AC04  When an experience is selected or deselected, the map updates
        consistently.
  AC05  Every element shown on the map can be traced back to its
        corresponding stop or experience.
  AC06  The map does not automatically imply driving directions or an
        optimized route.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from .map_page import render_personalized_map_html
from .models import User
from .repository import ItineraryRepository
from .us11_select_experiences import get_personalization

FIXED_STOP_MARKER_STYLE = "fixed_stop_numbered_pin"
SELECTED_EXPERIENCE_MARKER_STYLE = "highlighted_optional_experience"
MAP_ROUTING_NOTE = (
    "Displays all fixed stops in editor-defined route order together with "
    "selected optional experiences. Driving directions and route optimization "
    "are not calculated."
)


@dataclass(frozen=True)
class FixedStopMapMarker:
    element_type: str
    stop_id: str
    number: int
    label: str
    description: str
    latitude: float
    longitude: float
    marker_style: str
    highlighted: bool = False


@dataclass(frozen=True)
class ExperienceMapMarker:
    element_type: str
    experience_id: str
    segment_id: str
    segment_position: int
    from_stop_name: str
    to_stop_name: str
    label: str
    short_description: str
    operator_id: str
    price_display: str
    latitude: float
    longitude: float
    marker_style: str
    highlighted: bool = True
    is_selected: bool = True


@dataclass(frozen=True)
class PersonalizedMapView:
    tourist_id: str
    itinerary_id: str
    title: str
    theme: str
    geographic_area: str
    fixed_stop_markers: tuple[FixedStopMapMarker, ...]
    selected_experience_markers: tuple[ExperienceMapMarker, ...]
    selected_count: int
    driving_directions_included: bool = False
    route_optimization_applied: bool = False
    routing_note: str = MAP_ROUTING_NOTE


def get_personalized_map_data(
    tourist: User | None,
    repo: ItineraryRepository,
    itinerary_id: str,
) -> PersonalizedMapView:
    """Build structured map data with ordered fixed stops and highlighted selected experiences."""
    personalization = get_personalization(tourist, repo, itinerary_id)
    itinerary = repo.get(itinerary_id)

    fixed_stop_markers = tuple(
        FixedStopMapMarker(
            element_type="fixed_stop",
            stop_id=stop.id,
            number=index,
            label=stop.name,
            description=stop.description,
            latitude=stop.latitude,
            longitude=stop.longitude,
            marker_style=FIXED_STOP_MARKER_STYLE,
            highlighted=False,
        )
        for index, stop in enumerate(itinerary.stops, start=1)
    )

    selected_markers: list[ExperienceMapMarker] = []
    for seg in personalization.segments:
        for exp in seg.experiences:
            if not exp.is_selected:
                continue
            selected_markers.append(
                ExperienceMapMarker(
                    element_type="optional_experience",
                    experience_id=exp.id,
                    segment_id=seg.segment_id,
                    segment_position=seg.position,
                    from_stop_name=seg.from_stop_name,
                    to_stop_name=seg.to_stop_name,
                    label=exp.title,
                    short_description=exp.short_description,
                    operator_id=exp.operator_id,
                    price_display=exp.price_display,
                    latitude=exp.latitude,
                    longitude=exp.longitude,
                    marker_style=SELECTED_EXPERIENCE_MARKER_STYLE,
                    highlighted=True,
                    is_selected=True,
                )
            )

    return PersonalizedMapView(
        tourist_id=personalization.tourist_id,
        itinerary_id=personalization.itinerary_id,
        title=personalization.title,
        theme=personalization.theme,
        geographic_area=personalization.geographic_area,
        fixed_stop_markers=fixed_stop_markers,
        selected_experience_markers=tuple(selected_markers),
        selected_count=len(selected_markers),
        driving_directions_included=False,
        route_optimization_applied=False,
        routing_note=MAP_ROUTING_NOTE,
    )


def get_personalized_map_html(
    tourist: User | None,
    repo: ItineraryRepository,
    itinerary_id: str,
) -> str:
    """Render the interactive Leaflet HTML map for the tourist's current personalization."""
    map_view = get_personalized_map_data(tourist, repo, itinerary_id)
    return render_personalized_map_html(
        title=map_view.title,
        theme=map_view.theme,
        fixed_stop_markers=[asdict(m) for m in map_view.fixed_stop_markers],
        selected_experience_markers=[
            asdict(m) for m in map_view.selected_experience_markers
        ],
        routing_note=map_view.routing_note,
    )
"""US18 - Visualize the personalized itinerary on a map: REST endpoints."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from ...us18_personalized_map import (
    PersonalizedMapView,
    get_personalized_map_data,
    get_personalized_map_html,
)
from ..dependencies import CurrentUser, Repo

router = APIRouter(
    prefix="/tourist/itineraries/{itinerary_id}/personalization",
    tags=["US18 - Visualize personalized itinerary on a map"],
)


class FixedStopMapMarkerOut(BaseModel):
    element_type: str
    stop_id: str
    number: int
    label: str
    description: str
    latitude: float
    longitude: float
    marker_style: str
    highlighted: bool


class ExperienceMapMarkerOut(BaseModel):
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
    highlighted: bool
    is_selected: bool


class PersonalizedMapOut(BaseModel):
    tourist_id: str
    itinerary_id: str
    title: str
    theme: str
    geographic_area: str
    fixed_stop_markers: list[FixedStopMapMarkerOut]
    selected_experience_markers: list[ExperienceMapMarkerOut]
    selected_count: int
    driving_directions_included: bool
    route_optimization_applied: bool
    routing_note: str

    @classmethod
    def from_view(cls, view: PersonalizedMapView) -> PersonalizedMapOut:
        return cls(
            tourist_id=view.tourist_id,
            itinerary_id=view.itinerary_id,
            title=view.title,
            theme=view.theme,
            geographic_area=view.geographic_area,
            fixed_stop_markers=[
                FixedStopMapMarkerOut(**vars(m))
                for m in view.fixed_stop_markers
            ],
            selected_experience_markers=[
                ExperienceMapMarkerOut(**vars(m))
                for m in view.selected_experience_markers
            ],
            selected_count=view.selected_count,
            driving_directions_included=view.driving_directions_included,
            route_optimization_applied=view.route_optimization_applied,
            routing_note=view.routing_note,
        )


@router.get(
    "/map/data",
    response_model=PersonalizedMapOut,
    summary="Get structured map markers for the personalized itinerary",
)
def view_personalized_map_data(
    itinerary_id: str, user: CurrentUser, repo: Repo
):
    view = get_personalized_map_data(user, repo, itinerary_id)
    return PersonalizedMapOut.from_view(view)


@router.get(
    "/map",
    response_class=HTMLResponse,
    summary="View the personalized itinerary on an interactive map",
)
def view_personalized_map_page(
    itinerary_id: str, user: CurrentUser, repo: Repo
):
    return get_personalized_map_html(user, repo, itinerary_id)
"""US05 - Browse published thematic itineraries: REST endpoints  (GitHub issue #9)

Public endpoints: no login is needed (AC01).

    GET /catalog                      list of published itineraries (AC01, AC02, AC04, AC05)
    GET /catalog/{itinerary_id}       one published itinerary (AC03, AC04)
    GET /catalog/{itinerary_id}/map   web page with the stops on a map (AC03)
"""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from ...map_page import render_map_html
from ...us05_browse_itineraries import browse_published_itineraries, view_published_itinerary
from ..dependencies import Repo
from .us02_routes import MapMarkerOut
from .us03_routes import SegmentOut
from ...us17_view_experiences import get_available_experiences
from .us17_routes import SegmentExperiencesOut

router = APIRouter(prefix="/catalog", tags=["US05 - Browse published itineraries (public)"])


class ItinerarySummaryOut(BaseModel):
    id: str
    title: str
    theme: str
    short_description: str


class CatalogOut(BaseModel):
    items: list[ItinerarySummaryOut]
    message: str  # explanation shown when the list is empty (AC05)


class PublicStopOut(BaseModel):
    position: int
    name: str
    description: str
    latitude: float
    longitude: float


class ItineraryDetailOut(BaseModel):
    id: str
    title: str
    theme: str
    description: str
    geographic_area: str
    stops: list[PublicStopOut]
    segments: list[SegmentOut]
    map_markers: list[MapMarkerOut]
    experiences_by_segment: list[SegmentExperiencesOut]


@router.get("", response_model=CatalogOut, summary="List the published itineraries")
def get_catalog(repo: Repo):
    catalog = browse_published_itineraries(repo)
    return CatalogOut(
        items=[ItinerarySummaryOut(**vars(item)) for item in catalog.items],
        message=catalog.message,
    )


@router.get("/{itinerary_id}", response_model=ItineraryDetailOut, summary="Open a published itinerary")
def get_itinerary(itinerary_id: str, repo: Repo):
    detail = view_published_itinerary(repo, itinerary_id)
    experiences_view = get_available_experiences(repo, itinerary_id)
    return ItineraryDetailOut(
        id=detail.id,
        title=detail.title,
        theme=detail.theme,
        description=detail.description,
        geographic_area=detail.geographic_area,
        stops=[PublicStopOut(**vars(stop)) for stop in detail.stops],
        segments=[SegmentOut.from_segment(segment) for segment in detail.segments],
        map_markers=[MapMarkerOut(**marker) for marker in detail.map_markers],
        experiences_by_segment=[
            SegmentExperiencesOut.from_view(seg)
            for seg in experiences_view.segments
        ],
    )


@router.get("/{itinerary_id}/map", response_class=HTMLResponse,
            summary="See the stops of a published itinerary on a map (opens a web page)")
def get_itinerary_map(itinerary_id: str, repo: Repo):
    detail = view_published_itinerary(repo, itinerary_id)
    return render_map_html(detail.title, detail.theme, list(detail.map_markers))

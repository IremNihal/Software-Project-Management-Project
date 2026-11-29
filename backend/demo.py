"""Sprint 1 demo: an editor creates and publishes a route, and a tourist browses it.

Run it from the repository folder with:

    python backend/demo.py

(or "python demo.py" from inside the backend folder).
It prints every step in the terminal and creates the file
``itinerary_map.html``: open it in a web browser to see the stops on a map.
(The place names and coordinates are illustrative.)
"""

from pathlib import Path

from itinerary_system.errors import NotFoundError, ValidationError
from itinerary_system.map_page import render_map_html
from itinerary_system.models import Role, User
from itinerary_system.repository import ItineraryRepository
from itinerary_system.us01_create_itinerary import create_draft_itinerary
from itinerary_system.us02_manage_stops import add_stop
from itinerary_system.us03_order_stops import compute_segments, reorder_stops
from itinerary_system.us04_publish_itinerary import preview_publication, publish_itinerary
from itinerary_system.us05_browse_itineraries import (
    browse_published_itineraries,
    view_published_itinerary,
)

MAP_FILE = Path("itinerary_map.html")


def heading(text):
    print()
    print("=" * 70)
    print(text)
    print("=" * 70)


def write_map(detail, path=MAP_FILE):
    """Save a web page that shows the stops of ``detail`` on a map."""
    path.write_text(
        render_map_html(detail.title, detail.theme, list(detail.map_markers)), encoding="utf-8"
    )
    return path


def main():
    repo = ItineraryRepository()
    anna = User(id="ed-1", name="Anna", role=Role.EDITOR)

    # ------------------------------------------------------------------ US05
    heading("US05 - A tourist opens the catalog before anything is published")
    catalog = browse_published_itineraries(repo)
    print("Message shown:", catalog.message)

    # ------------------------------------------------------------------ US01
    heading("US01 - Anna (editor) creates a draft itinerary")
    try:
        create_draft_itinerary(anna, repo, title="", theme="Medieval heritage",
                               description="", geographic_area="Umbria, Italy")
    except ValidationError as error:
        print("Attempt with missing fields was refused:")
        for problem in error.problems:
            print("  -", problem)

    itinerary = create_draft_itinerary(
        anna,
        repo,
        title="Abbeys and Medieval Villages",
        theme="Medieval heritage",
        description=(
            "A slow journey through Benedictine abbeys, hill villages and a medieval "
            "fortress, following the roads walked by pilgrims and merchants."
        ),
        geographic_area="Umbria, Italy",
    )
    print(f"Created {itinerary.id}: '{itinerary.title}' - status {itinerary.status.value}")

    # ------------------------------------------------------------------ US02
    heading("US02 - Anna adds geolocated fixed stops")
    a = add_stop(anna, repo, itinerary.id, "Santa Maria Abbey", "Benedictine abbey", 43.070, 12.620)
    b = add_stop(anna, repo, itinerary.id, "San Pietro Village", "Hilltop village", 43.010, 12.700)
    d = add_stop(anna, repo, itinerary.id, "Medieval Fortress", "13th-century fortress", 42.900, 12.950)
    c = add_stop(anna, repo, itinerary.id, "San Benedetto Monastery", "Monastery", 42.950, 12.850)
    for stop in (a, b, d, c):
        print(f"  added {stop.id}  {stop.name:<25} ({stop.latitude}, {stop.longitude})")

    try:
        add_stop(anna, repo, itinerary.id, "Wrong place", "Typo in latitude", 430.7, 12.62)
    except ValidationError as error:
        print("Stop with wrong coordinates was refused:", error.problems[0])

    # ------------------------------------------------------------------ US03
    heading("US03 - Anna puts the stops in the right order")
    print("The Monastery was added after the Fortress, so the order is fixed:")
    segments = reorder_stops(anna, repo, itinerary.id, [a.id, b.id, c.id, d.id])
    for segment in segments:
        print(f"  segment {segment.position}: {segment.label:<50} {segment.distance_km:6.2f} km")

    # ------------------------------------------------------------------ US04
    heading("US04 - Publication")
    incomplete = create_draft_itinerary(anna, repo, "Wine roads", "Food and wine",
                                        "Wineries of the hills.", "Umbria, Italy")
    print(f"'{incomplete.title}' is not ready. Shortcomings shown to the editor:")
    for problem in preview_publication(anna, repo, incomplete.id):
        print("  -", problem)

    published = publish_itinerary(anna, repo, itinerary.id)
    print(f"'{published.title}' is now {published.status.value}; "
          f"operator participation is {published.participation.value}.")

    # ------------------------------------------------------------------ US05
    heading("US05 - A tourist browses the catalog (no login)")
    for item in browse_published_itineraries(repo).items:
        print(f"* {item.title}  [{item.theme}]")
        print(f"  {item.short_description}")

    detail = view_published_itinerary(repo, itinerary.id)
    print()
    print(f"Opening '{detail.title}':")
    print(" ", detail.description)
    for stop in detail.stops:
        print(f"  {stop.position}. {stop.name:<25} ({stop.latitude}, {stop.longitude})")
    total = sum(segment.distance_km for segment in compute_segments(published))
    print(f"  Route length (straight lines): {total:.1f} km")

    try:
        view_published_itinerary(repo, incomplete.id)
    except NotFoundError as error:
        print(f"\nTrying to open the draft '{incomplete.title}':", error)

    map_path = write_map(detail)
    print(f"\nMap created: open the file '{map_path.resolve()}' in your web browser.")


if __name__ == "__main__":
    main()

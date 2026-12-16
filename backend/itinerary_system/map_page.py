"""A small web page that shows the stops of an itinerary on a map.

Used by the tourist's public view (US05 AC03) and by demo.py. The map is
drawn by Leaflet with OpenStreetMap tiles, the map library proposed in TECH-01.
An internet connection is needed to see the map.
"""

from __future__ import annotations

import html
import json


def _script_json(value: object) -> str:
    """Write data as JSON that is safe inside a <script> block.

    ``<``, ``>`` and ``&`` become ``\\u003c``, ``\\u003e`` and ``\\u0026``, so text
    such as ``</script>`` cannot end the script early.
    """
    return (
        json.dumps(value)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


def render_map_html(title: str, theme: str, markers: list[dict]) -> str:
    """Return a complete HTML page with one numbered marker per stop, joined in order.

    Leaflet shows tooltip text as HTML, so each stop name is HTML-escaped first:
    a name like ``<img src=x onerror=...>`` is displayed as text, never run.
    """
    points = [
        {
            "number": m["number"],
            "label": html.escape(m["label"]),
            "lat": m["latitude"],
            "lon": m["longitude"],
        }
        for m in markers
    ]
    heading = html.escape(f"{title} - {theme}")
    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>{heading}</title>
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <style>
    body {{ margin: 0; font-family: sans-serif; }}
    h1 {{ font-size: 18px; margin: 10px; }}
    #map {{ height: 90vh; }}
  </style>
</head>
<body>
  <h1>{heading}</h1>
  <div id="map"></div>
  <script>
    const stops = {_script_json(points)};
    const map = L.map('map');
    L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png',
                {{ attribution: '&copy; OpenStreetMap contributors' }}).addTo(map);
    const points = stops.map(s => [s.lat, s.lon]);
    stops.forEach(s => L.marker([s.lat, s.lon]).addTo(map)
                        .bindTooltip(s.number + '. ' + s.label, {{ permanent: true }}));
    if (points.length > 0) {{
      L.polyline(points).addTo(map);
      map.fitBounds(points, {{ padding: [40, 40], maxZoom: 14 }});
    }} else {{
      map.setView([0, 0], 2);
    }}
  </script>
</body>
</html>
"""
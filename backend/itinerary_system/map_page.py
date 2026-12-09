"""A small web page that shows the stops of an itinerary on a map.

Used by the tourist's public view (US05 AC03) and by demo.py. The map is
drawn by Leaflet with OpenStreetMap tiles, the map library proposed in TECH-01.
An internet connection is needed to see the map.
"""

from __future__ import annotations

import html
import json


def render_map_html(title: str, theme: str, markers: list[dict]) -> str:
    """Return a complete HTML page with one numbered marker per stop, joined in order."""
    points = [
        {"number": m["number"], "label": m["label"], "lat": m["latitude"], "lon": m["longitude"]}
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
    const stops = {json.dumps(points)};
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
def render_personalized_map_html(
    title: str,
    theme: str,
    fixed_stop_markers: list[dict],
    selected_experience_markers: list[dict],
    routing_note: str,
) -> str:
    """Return an HTML Leaflet map showing fixed stops in order and highlighted selected experiences."""
    heading = html.escape(f"{title} - {theme} (Personalized Map)")
    escaped_note = html.escape(routing_note)
    fixed_json = json.dumps(fixed_stop_markers).replace("</", "<\\/")
    exp_json = json.dumps(selected_experience_markers).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>{heading}</title>
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <style>
    body {{ margin: 0; font-family: sans-serif; }}
    .header {{ padding: 10px 14px; background: #f8fafc; border-bottom: 1px solid #e2e8f0; }}
    h1 {{ font-size: 18px; margin: 0 0 6px 0; }}
    .note {{ font-size: 12px; color: #475569; margin: 0 0 6px 0; }}
    .legend {{ display: flex; gap: 16px; font-size: 13px; align-items: center; }}
    .legend-item {{ display: inline-flex; align-items: center; gap: 6px; }}
    .swatch-stop {{ width: 12px; height: 12px; border-radius: 50%; background: #1d4ed8; display: inline-block; }}
    .swatch-exp {{ width: 12px; height: 12px; border-radius: 50%; background: #ea580c; border: 2px solid #9a3412; display: inline-block; }}
    #map {{ height: 84vh; }}
  </style>
</head>
<body>
  <div class="header">
    <h1>{heading}</h1>
    <p class="note">{escaped_note}</p>
    <div class="legend">
      <span class="legend-item"><span class="swatch-stop"></span>Fixed stop (route order)</span>
      <span class="legend-item"><span class="swatch-exp"></span>Selected optional experience (highlighted)</span>
    </div>
  </div>
  <div id="map"></div>
  <script>
    const fixedStops = {fixed_json};
    const selectedExperiences = {exp_json};
    const map = L.map('map');
    L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png',
                {{ attribution: '&copy; OpenStreetMap contributors' }}).addTo(map);

    const stopPoints = fixedStops.map(s => [s.latitude, s.longitude]);
    const allPoints = [...stopPoints];

    fixedStops.forEach(s => {{
      L.marker([s.latitude, s.longitude])
        .addTo(map)
        .bindTooltip(s.number + '. ' + s.label, {{ permanent: true }})
        .bindPopup('<strong>Fixed Stop #' + s.number + ': ' + s.label + '</strong><br>ID: ' + s.stop_id);
    }});

    if (stopPoints.length > 0) {{
      L.polyline(stopPoints, {{ color: '#1d4ed8', weight: 4 }}).addTo(map);
    }}

    selectedExperiences.forEach(e => {{
      allPoints.push([e.latitude, e.longitude]);
      L.circleMarker([e.latitude, e.longitude], {{
        radius: 10,
        color: '#9a3412',
        weight: 3,
        fillColor: '#ea580c',
        fillOpacity: 0.9,
        className: 'highlighted-experience-marker'
      }})
        .addTo(map)
        .bindTooltip('★ ' + e.label + ' (' + e.price_display + ')', {{ permanent: true }})
        .bindPopup(
          '<strong>Selected Experience: ' + e.label + '</strong><br>' +
          'ID: ' + e.experience_id + '<br>' +
          'Segment: ' + e.segment_id + '<br>' +
          'Price: ' + e.price_display
        );
    }});

    if (allPoints.length > 0) {{
      map.fitBounds(allPoints, {{ padding: [40, 40], maxZoom: 14 }});
    }} else {{
      map.setView([0, 0], 2);
    }}
  </script>
</body>
</html>
"""
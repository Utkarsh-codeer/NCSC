"""
=============================================================================
JalDrishti — Moti Jheel Authoritative Vector Boundary from OpenStreetMap
=============================================================================
SOURCE: Overpass API (https://overpass-api.de) — OpenStreetMap (ODbL License)
  - Queries OSM for the twin reservoir compartments of Moti Jheel, Kanpur:
      • way 33099232 (South compartment, natural=water, water=reservoir)
      • way 33099233 (North compartment, natural=water, water=reservoir)
  - Projects to metric UTM Zone 44N (EPSG:32644) to compute exact polygon areas.
  - Clearly distinguishes vector map reference data from physical field GPS walks.

OUTPUTS:
  data/ground_truth/moti_jheel_osm_boundary.geojson  ← Multi-feature GeoJSON
  data/ground_truth/moti_jheel_perimeter.gpx         ← Dual-track GPX vector reference
  data/ground_truth/moti_jheel_osm_data.json         ← Full Overpass response & metadata
=============================================================================
"""

import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

from pyproj import Transformer
from shapely.geometry import Polygon, mapping
from shapely.ops import unary_union

from jaldrishti.config import load_config

OUTPUT_DIR = Path("data/ground_truth")
OUTPUT_GEOJSON = OUTPUT_DIR / "moti_jheel_osm_boundary.geojson"
OUTPUT_GPX = OUTPUT_DIR / "moti_jheel_perimeter.gpx"
OUTPUT_JSON = OUTPUT_DIR / "moti_jheel_osm_data.json"


def query_osm_overpass_by_ids(way_ids: List[int], lat: float, lon: float, radius_m: int = 1500) -> Dict[str, Any]:
    """Query Overpass API specifically for configured Moti Jheel way IDs and nearby water polygons."""
    way_selectors = "\n  ".join(f"way({wid});" for wid in way_ids)
    query = f"""
[out:json][timeout:30];
(
  {way_selectors}
  way["natural"="water"](around:{radius_m},{lat},{lon});
  way["water"="reservoir"](around:{radius_m},{lat},{lon});
);
out body;
>;
out skel qt;
"""
    encoded = urllib.parse.quote(query)
    url = f"https://overpass-api.de/api/interpreter?data={encoded}"
    req = urllib.request.Request(url, headers={"User-Agent": "JalDrishti-Research/2.1"})
    with urllib.request.urlopen(req, timeout=45) as response:
        return json.loads(response.read().decode("utf-8"))


def extract_compartments(
    osm_data: Dict[str, Any],
    preferred_way_ids: List[int],
    center_lat: float,
    center_lon: float,
    max_centroid_dist_m: float = 500.0,
) -> List[Dict[str, Any]]:
    """Extract Moti Jheel water compartment polygons with UTM area calculations."""
    nodes = {
        el["id"]: (float(el["lon"]), float(el["lat"]))
        for el in osm_data.get("elements", [])
        if el.get("type") == "node"
    }
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32644", always_xy=True)
    cx, cy = tr.transform(center_lon, center_lat)

    compartments = []
    seen_ids = set()

    for el in osm_data.get("elements", []):
        if el.get("type") != "way":
            continue
        wid = int(el["id"])
        if wid in seen_ids:
            continue
        tags = el.get("tags", {})
        if not (tags.get("natural") == "water" or "water" in tags):
            continue

        coords_wgs84 = [nodes[nid] for nid in el.get("nodes", []) if nid in nodes]
        if len(coords_wgs84) < 4:
            continue

        utm_pts = [tr.transform(lon, lat) for lon, lat in coords_wgs84]
        poly_utm = Polygon(utm_pts)
        poly_wgs = Polygon(coords_wgs84)
        dist_m = ((poly_utm.centroid.x - cx) ** 2 + (poly_utm.centroid.y - cy) ** 2) ** 0.5

        if wid in preferred_way_ids or dist_m <= max_centroid_dist_m:
            seen_ids.add(wid)
            label = (
                "south_compartment" if poly_utm.centroid.y < cy else "north_compartment"
            )
            compartments.append({
                "way_id": wid,
                "label": label,
                "tags": tags,
                "node_count": len(coords_wgs84),
                "area_m2": round(float(poly_utm.area), 2),
                "perimeter_m": round(float(poly_utm.length), 2),
                "centroid_lat": round(float(poly_wgs.centroid.y), 6),
                "centroid_lon": round(float(poly_wgs.centroid.x), 6),
                "coords_wgs84": coords_wgs84,
                "poly_wgs84": poly_wgs,
                "poly_utm": poly_utm,
            })

    # Sort deterministically: south first, then north
    compartments.sort(key=lambda c: c["centroid_lat"])
    return compartments


def write_geojson(compartments: List[Dict[str, Any]], union_area_m2: float) -> None:
    features = []
    for comp in compartments:
        features.append({
            "type": "Feature",
            "properties": {
                "osm_way_id": comp["way_id"],
                "compartment": comp["label"],
                "tags": comp["tags"],
                "node_count": comp["node_count"],
                "area_m2": comp["area_m2"],
                "perimeter_m": comp["perimeter_m"],
                "source": "OpenStreetMap Overpass API (ODbL)",
            },
            "geometry": mapping(comp["poly_wgs84"]),
        })

    union_wgs = unary_union([c["poly_wgs84"] for c in compartments])
    features.append({
        "type": "Feature",
        "properties": {
            "compartment": "combined_basin",
            "osm_way_ids": [c["way_id"] for c in compartments],
            "area_m2": round(float(union_area_m2), 2),
            "source": "OpenStreetMap Overpass API (ODbL)",
        },
        "geometry": mapping(union_wgs),
    })

    geojson = {
        "type": "FeatureCollection",
        "name": "Moti_Jheel_Kanpur_OSM_Boundary",
        "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:OGC:1.3:CRS84"}},
        "features": features,
    }
    with open(OUTPUT_GEOJSON, "w", encoding="utf-8") as f:
        json.dump(geojson, f, indent=2)


def write_gpx(compartments: List[Dict[str, Any]]) -> None:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    way_str = ", ".join(str(c["way_id"]) for c in compartments)
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<gpx version="1.1" creator="JalDrishti-Research-2.1"',
        '     xmlns="http://www.topografix.com/GPX/1/1"',
        '     xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"',
        '     xsi:schemaLocation="http://www.topografix.com/GPX/1/1 http://www.topografix.com/GPX/1/1/gpx.xsd">',
        "  <metadata>",
        f"    <name>Moti Jheel Twin Reservoirs — OpenStreetMap Vector Reference</name>",
        f"    <desc>OSM Overpass API ways [{way_str}] (ODbL). Vector reference boundary (not field GPS walk). Generated: {now}</desc>",
        f"    <time>{now}</time>",
        "  </metadata>",
    ]
    for comp in compartments:
        lines.append("  <trk>")
        lines.append(f"    <name>Moti Jheel {comp['label']} (OSM way {comp['way_id']})</name>")
        lines.append("    <trkseg>")
        for lon, lat in comp["coords_wgs84"]:
            lines.append(f'      <trkpt lat="{lat}" lon="{lon}"></trkpt>')
        lines.append("    </trkseg>")
        lines.append("  </trk>")
    lines.append("</gpx>")

    with open(OUTPUT_GPX, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main() -> None:
    cfg = load_config("config.yaml")
    lat = cfg.site.latitude
    lon = cfg.site.longitude
    way_ids = cfg.site.osm_way_ids

    print("=" * 72)
    print("  JalDrishti — Fetching Authoritative Moti Jheel OSM Boundary")
    print(f"  Target: {cfg.site.name} ({lat}°N, {lon}°E) | Ways: {way_ids}")
    print("=" * 72)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    osm_data = query_osm_overpass_by_ids(way_ids, lat, lon, radius_m=1500)
    compartments = extract_compartments(osm_data, way_ids, lat, lon)

    if not compartments:
        raise RuntimeError(
            "Overpass API returned 0 Moti Jheel water polygons. "
            "Refusing to silently substitute a synthetic ellipse."
        )

    union_utm = unary_union([c["poly_utm"] for c in compartments])
    union_area = float(union_utm.area)

    write_geojson(compartments, union_area)
    write_gpx(compartments)

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump({
            "metadata": {
                "query_lat": lat,
                "query_lon": lon,
                "preferred_osm_way_ids": way_ids,
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                "api": "Overpass API (overpass-api.de)",
                "data_source": "OpenStreetMap contributors (ODbL)",
                "is_synthetic_fallback": False,
                "ground_truth_status": "OSM_VECTOR_REFERENCE_NOT_FIELD_DGPS",
                "total_mapped_basin_area_m2": round(union_area, 2),
                "compartments": [
                    {
                        "way_id": c["way_id"],
                        "label": c["label"],
                        "node_count": c["node_count"],
                        "area_m2": c["area_m2"],
                        "perimeter_m": c["perimeter_m"],
                        "centroid_lat": c["centroid_lat"],
                        "centroid_lon": c["centroid_lon"],
                    }
                    for c in compartments
                ],
            },
            "osm_response": osm_data,
        }, f, indent=2)

    for c in compartments:
        print(f"  ✓ OSM way {c['way_id']} ({c['label']}): {c['node_count']} nodes, area = {c['area_m2']:,.1f} m²")
    print(f"  ✓ Combined Mapped Basin Area: {union_area:,.1f} m² ({union_area / 10000:.3f} ha)")
    print(f"  ✓ Saved GeoJSON: {OUTPUT_GEOJSON}")
    print(f"  ✓ Saved GPX    : {OUTPUT_GPX}")
    print(f"  ✓ Saved JSON   : {OUTPUT_JSON}")
    print("=" * 72)


if __name__ == "__main__":
    main()

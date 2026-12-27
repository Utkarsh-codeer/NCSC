"""
=============================================================================
JalDrishti — Authoritative Moti Jheel OSM Boundary Retrieval (Module B1-B8)
=============================================================================
Queries OpenStreetMap Overpass API (ODbL) for Moti Jheel twin reservoirs:
  - way 33099232 (South compartment)
  - way 33099233 (North compartment)
Validates polygon closure, validity, non-overlap, and metric UTM area.
Outputs:
  - data/ground_truth/moti_jheel_osm_boundary.geojson
  - data/ground_truth/moti_jheel_perimeter.gpx
  - data/ground_truth/moti_jheel_osm_data.json
=============================================================================
"""

import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from pyproj import Transformer
from shapely.geometry import Polygon, mapping
from shapely.ops import unary_union

from jaldrishti.config import load_config
from jaldrishti.spatial import validate_crs_is_metric_utm, validate_polygon_geometry

OUTPUT_DIR = Path("data/ground_truth")
OUTPUT_GEOJSON = OUTPUT_DIR / "moti_jheel_osm_boundary.geojson"
OUTPUT_GPX = OUTPUT_DIR / "moti_jheel_perimeter.gpx"
OUTPUT_JSON = OUTPUT_DIR / "moti_jheel_osm_data.json"


def query_osm_overpass_by_ids(way_ids: List[int], lat: float, lon: float, radius_m: int = 1500) -> Dict[str, Any]:
    """Query Overpass API for configured Moti Jheel OSM way IDs."""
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
    req = urllib.request.Request(url, headers={"User-Agent": "JalDrishti-Research/3.0"})
    with urllib.request.urlopen(req, timeout=45) as response:
        return json.loads(response.read().decode("utf-8"))


def extract_compartments(
    osm_data: Dict[str, Any],
    preferred_way_ids: List[int],
    center_lat: float,
    center_lon: float,
    target_crs: str = "EPSG:32644",
    max_centroid_dist_m: float = 500.0,
) -> List[Dict[str, Any]]:
    """Extract, close, validate, and project OSM water compartments."""
    validate_crs_is_metric_utm(target_crs)
    nodes = {
        el["id"]: (float(el["lon"]), float(el["lat"]))
        for el in osm_data.get("elements", [])
        if el.get("type") == "node"
    }
    tr = Transformer.from_crs("EPSG:4326", target_crs, always_xy=True)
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
        # Ensure explicit ring closure
        if coords_wgs84[0] != coords_wgs84[-1]:
            coords_wgs84.append(coords_wgs84[0])

        utm_pts = [tr.transform(lon, lat) for lon, lat in coords_wgs84]
        poly_utm = Polygon(utm_pts)
        poly_wgs = Polygon(coords_wgs84)
        dist_m = ((poly_utm.centroid.x - cx) ** 2 + (poly_utm.centroid.y - cy) ** 2) ** 0.5

        if wid in preferred_way_ids or dist_m <= max_centroid_dist_m:
            seen_ids.add(wid)
            label = "south_compartment" if poly_utm.centroid.y < cy else "north_compartment"
            val_meta = validate_polygon_geometry(poly_utm, label)
            compartments.append({
                "way_id": wid,
                "label": label,
                "tags": tags,
                "node_count": len(coords_wgs84),
                "area_m2": val_meta["area_m2"],
                "perimeter_m": val_meta["perimeter_m"],
                "is_valid": val_meta["is_valid"],
                "centroid_lat": round(float(poly_wgs.centroid.y), 6),
                "centroid_lon": round(float(poly_wgs.centroid.x), 6),
                "coords_wgs84": coords_wgs84,
                "poly_wgs84": poly_wgs,
                "poly_utm": poly_utm,
            })

    compartments.sort(key=lambda c: c["centroid_lat"])
    if len(compartments) == 2:
        overlap = float(compartments[0]["poly_utm"].intersection(compartments[1]["poly_utm"]).area)
        if overlap > 0.01:
            raise ValueError(f"Compartments overlap by {overlap:.2f} m².")
    return compartments


def write_geojson(
    compartments: List[Dict[str, Any]],
    union_area_m2: float,
    basin_buf_m: float,
    riparian_buf_m: float,
    target_crs: str,
) -> None:
    """Export individual compartments, combined basin, 10m buffer, and 250m riparian ring to WGS84 GeoJSON."""
    tr_inv = Transformer.from_crs(target_crs, "EPSG:4326", always_xy=True)

    def _utm_to_wgs_geom(g):
        if g.geom_type == "Polygon":
            ext = [tr_inv.transform(x, y) for x, y in g.exterior.coords]
            holes = [[tr_inv.transform(x, y) for x, y in ring.coords] for ring in g.interiors]
            return mapping(Polygon(ext, holes))
        return mapping(unary_union([
            Polygon([tr_inv.transform(x, y) for x, y in p.exterior.coords]) for p in g.geoms
        ]))

    union_utm = unary_union([c["poly_utm"] for c in compartments])
    buf_utm = union_utm.buffer(basin_buf_m)
    ring_utm = union_utm.buffer(riparian_buf_m).difference(buf_utm)

    features = []
    for comp in compartments:
        features.append({
            "type": "Feature",
            "properties": {
                "osm_way_id": comp["way_id"],
                "compartment": comp["label"],
                "tags": comp["tags"],
                "node_count": comp["node_count"],
                "mapped_area_m2": round(comp["area_m2"], 2),
                "perimeter_m": round(comp["perimeter_m"], 2),
                "attribution": "© OpenStreetMap contributors (ODbL)",
            },
            "geometry": mapping(comp["poly_wgs84"]),
        })

    features.append({
        "type": "Feature",
        "properties": {
            "compartment": "combined_basin",
            "osm_way_ids": [c["way_id"] for c in compartments],
            "mapped_area_m2": round(float(union_area_m2), 2),
            "note": "OSM vector mapped basin area (NOT volumetric reservoir capacity).",
            "attribution": "© OpenStreetMap contributors (ODbL)",
        },
        "geometry": mapping(unary_union([c["poly_wgs84"] for c in compartments])),
    })
    features.append({
        "type": "Feature",
        "properties": {
            "compartment": "shoreline_buffer_10m",
            "buffer_distance_m": basin_buf_m,
            "mapped_area_m2": round(float(buf_utm.area), 2),
        },
        "geometry": _utm_to_wgs_geom(buf_utm),
    })
    features.append({
        "type": "Feature",
        "properties": {
            "compartment": "riparian_ring_250m",
            "inner_exclusion_m": basin_buf_m,
            "outer_radius_m": riparian_buf_m,
            "mapped_area_m2": round(float(ring_utm.area), 2),
        },
        "geometry": _utm_to_wgs_geom(ring_utm),
    })

    geojson = {
        "type": "FeatureCollection",
        "name": "Moti_Jheel_Kanpur_Authoritative_Spatial_Domains",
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
        '<gpx version="1.1" creator="JalDrishti-Research-3.0"',
        '     xmlns="http://www.topografix.com/GPX/1/1">',
        "  <metadata>",
        "    <name>Moti Jheel Twin Reservoirs — OpenStreetMap Vector Reference</name>",
        f"    <desc>OSM Overpass API ways [{way_str}] ((c) OpenStreetMap contributors, ODbL). Vector reference boundary, NOT a physical field GPS walk. Generated: {now}</desc>",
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
    lat, lon, way_ids = cfg.site.latitude, cfg.site.longitude, cfg.site.osm_way_ids
    target_crs = cfg.ground_truth.target_crs

    print("=" * 74)
    print("  JalDrishti — Authoritative OSM Boundary Verification (Module B)")
    print("=" * 74)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    osm_data = query_osm_overpass_by_ids(way_ids, lat, lon, radius_m=1500)
    compartments = extract_compartments(osm_data, way_ids, lat, lon, target_crs=target_crs)
    if len(compartments) < 2:
        raise RuntimeError(f"Expected 2 Moti Jheel compartments from OSM, found {len(compartments)}.")

    union_utm = unary_union([c["poly_utm"] for c in compartments])
    union_area = float(union_utm.area)

    write_geojson(compartments, union_area, cfg.site.basin_buffer_m, cfg.site.riparian_buffer_m, target_crs)
    write_gpx(compartments)

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump({
            "metadata": {
                "query_lat": lat,
                "query_lon": lon,
                "preferred_osm_way_ids": way_ids,
                "metric_crs": target_crs,
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                "api": "Overpass API (overpass-api.de)",
                "attribution": "© OpenStreetMap contributors (ODbL)",
                "license": "ODbL 1.0",
                "is_synthetic_fallback": False,
                "ground_truth_status": "OSM_VECTOR_REFERENCE_NOT_FIELD_DGPS",
                "osm_mapped_basin_area_m2": round(union_area, 2),
                "compartments": [
                    {k: c[k] for k in ("way_id", "label", "node_count", "area_m2", "perimeter_m", "is_valid", "centroid_lat", "centroid_lon")}
                    for c in compartments
                ],
            },
            "osm_response": osm_data,
        }, f, indent=2)

    for c in compartments:
        print(f"  ✓ {c['label']} (way {c['way_id']}): {c['node_count']} pts, valid={c['is_valid']}, area={c['area_m2']:,.2f} m²")
    print(f"  ✓ Combined OSM Mapped Basin Area: {union_area:,.2f} m² ({union_area / 10000:.4f} ha)")
    print("=" * 74)


if __name__ == "__main__":
    main()

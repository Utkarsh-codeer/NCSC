"""
Geographic Boundary, CRS & Spatial Mask Integrity Module (Module B1-B13).
Enforces:
  - Explicit WGS84 (EPSG:4326) -> UTM Zone 44N (EPSG:32644) metric projection
  - Geometry validity, polygon closure, self-intersection & overlap assertions
  - Authoritative disjoint mask generation (south, north, basin, 10m buffer, 250m riparian ring)
  - Pixel-center-in-polygon inclusion rule & mixed-pixel boundary uncertainty quantification
"""

import json
from pathlib import Path
from typing import Any, Dict, Tuple

import numpy as np
from pyproj import CRS, Transformer
from shapely import contains_xy
from shapely.geometry import MultiPolygon, Polygon, shape
from shapely.ops import unary_union
from shapely.validation import explain_validity


def validate_polygon_geometry(poly: Polygon, name: str) -> Dict[str, Any]:
    """Verify Shapely polygon validity, ring closure, positive area, and non-degeneracy."""
    if poly.is_empty:
        raise ValueError(f"Geometry '{name}' is empty.")
    if not poly.is_valid:
        raise ValueError(f"Geometry '{name}' is invalid: {explain_validity(poly)}")
    if isinstance(poly, Polygon):
        if not poly.exterior.is_ring:
            raise ValueError(f"Geometry '{name}' exterior ring is not closed.")
    if poly.area <= 0.0:
        raise ValueError(f"Geometry '{name}' has non-positive area: {poly.area}")

    return {
        "name": name,
        "geom_type": poly.geom_type,
        "is_valid": bool(poly.is_valid),
        "is_simple": bool(poly.is_simple),
        "area_m2": round(float(poly.area), 4),
        "perimeter_m": round(float(poly.length), 4),
        "bounds_utm": [round(float(b), 3) for b in poly.bounds],
    }


def validate_crs_is_metric_utm(crs_str: str) -> None:
    """Confirm target CRS is a projected metric CRS (meters), never geographic degrees."""
    crs = CRS.from_user_input(crs_str)
    if not crs.is_projected:
        raise ValueError(f"Area calculation requires a projected CRS, got geographic CRS: {crs_str}")
    unit_name = (crs.axis_info[0].unit_name or "").lower()
    if "metre" not in unit_name and "meter" not in unit_name:
        raise ValueError(f"Expected meter units for projected CRS, got {unit_name}")


def load_validated_study_geometries(
    geojson_path: Path,
    target_crs: str = "EPSG:32644",
    basin_buffer_m: float = 10.0,
    riparian_buffer_m: float = 250.0,
) -> Dict[str, Any]:
    """
    Load OSM compartment geometries, project to metric UTM CRS, verify validity &
    compartment non-overlap, and construct strictly disjoint study-area geometries.
    """
    validate_crs_is_metric_utm(target_crs)
    if not geojson_path.is_file():
        raise FileNotFoundError(f"Authoritative GeoJSON not found: {geojson_path}")

    with open(geojson_path, "r", encoding="utf-8") as f:
        gj = json.load(f)

    tr = Transformer.from_crs("EPSG:4326", target_crs, always_xy=True)

    def _proj(geom_dict) -> Any:
        g = shape(geom_dict)
        if g.geom_type == "Polygon":
            return Polygon([tr.transform(x, y) for x, y in g.exterior.coords])
        if g.geom_type == "MultiPolygon":
            return unary_union([Polygon([tr.transform(x, y) for x, y in p.exterior.coords]) for p in g.geoms])
        raise ValueError(f"Unsupported geometry type: {g.geom_type}")

    raw_geoms = {}
    for feat in gj["features"]:
        comp = feat["properties"]["compartment"]
        raw_geoms[comp] = _proj(feat["geometry"])

    south = raw_geoms["south_compartment"]
    north = raw_geoms["north_compartment"]

    south_meta = validate_polygon_geometry(south, "south_compartment")
    north_meta = validate_polygon_geometry(north, "north_compartment")

    overlap_area = float(south.intersection(north).area)
    if overlap_area > 0.01:
        raise ValueError(f"South and North compartments unexpectedly overlap by {overlap_area:.2f} m².")

    combined = unary_union([south, north])
    combined_meta = validate_polygon_geometry(combined, "combined_basin")

    shoreline_buf = combined.buffer(basin_buffer_m)
    buf_meta = validate_polygon_geometry(shoreline_buf, "shoreline_buffer_10m")

    riparian_outer = combined.buffer(riparian_buffer_m)
    riparian_ring = riparian_outer.difference(shoreline_buf)
    ring_meta = validate_polygon_geometry(riparian_ring, "riparian_ring_250m")

    # Verify strict geometric disjointness between reservoir buffer and riparian ring
    ring_overlap = float(shoreline_buf.intersection(riparian_ring).area)
    if ring_overlap > 1e-3:
        raise AssertionError(f"Riparian ring overlaps reservoir buffer by {ring_overlap} m².")

    return {
        "crs": target_crs,
        "south_compartment": south,
        "north_compartment": north,
        "combined_basin": combined,
        "shoreline_buffer_10m": shoreline_buf,
        "riparian_ring_250m": riparian_ring,
        "validation_report": {
            "crs": target_crs,
            "compartment_overlap_m2": round(overlap_area, 4),
            "buffer_riparian_overlap_m2": round(ring_overlap, 6),
            "geometries": {
                "south_compartment": south_meta,
                "north_compartment": north_meta,
                "combined_basin": combined_meta,
                "shoreline_buffer_10m": buf_meta,
                "riparian_ring_250m": ring_meta,
            },
        },
    }


def build_canonical_raster_masks(
    geoms: Dict[str, Any],
    pixel_size_m: float = 10.0,
) -> Dict[str, Any]:
    """
    Construct canonical UTM 10m grid and pixel-center boolean masks.
    Pixel inclusion rule (Module B10): A pixel belongs to a geometry iff its
    10m x 10m cell center (x_center, y_center) falls strictly inside the polygon.
    """
    riparian_outer = geoms["riparian_ring_250m"]
    minx, miny, maxx, maxy = riparian_outer.bounds

    gx0 = np.floor(minx / pixel_size_m) * pixel_size_m
    gx1 = np.ceil(maxx / pixel_size_m) * pixel_size_m
    gy0 = np.floor(miny / pixel_size_m) * pixel_size_m
    gy1 = np.ceil(maxy / pixel_size_m) * pixel_size_m

    nx = int(round((gx1 - gx0) / pixel_size_m))
    ny = int(round((gy1 - gy0) / pixel_size_m))
    if nx % 2 != 0:
        nx += 1
    if ny % 2 != 0:
        ny += 1

    xs = gx0 + (np.arange(nx) + 0.5) * pixel_size_m
    ys = gy1 - (np.arange(ny) + 0.5) * pixel_size_m
    XX, YY = np.meshgrid(xs, ys)

    south_mask = contains_xy(geoms["south_compartment"], XX, YY)
    north_mask = contains_xy(geoms["north_compartment"], XX, YY)
    basin_mask = contains_xy(geoms["combined_basin"], XX, YY)
    basin_buf_mask = contains_xy(geoms["shoreline_buffer_10m"], XX, YY)
    riparian_ring_mask = contains_xy(geoms["riparian_ring_250m"], XX, YY)

    # Hard runtime assertion: riparian ring must NEVER overlap basin or buffer masks (Module B9)
    if np.any(riparian_ring_mask & basin_buf_mask):
        raise AssertionError("Pixel overlap detected between riparian_ring_mask and basin_buf_mask.")
    if np.any(south_mask & north_mask):
        raise AssertionError("Pixel overlap detected between south_mask and north_mask.")

    return {
        "crs": geoms["crs"],
        "pixel_size_m": pixel_size_m,
        "pixel_area_m2": pixel_size_m ** 2,
        "gx0": float(gx0),
        "gy1": float(gy1),
        "nx": nx,
        "ny": ny,
        "xs": xs,
        "ys": ys,
        "XX": XX,
        "YY": YY,
        "south_mask": south_mask,
        "north_mask": north_mask,
        "basin_mask": basin_mask,
        "basin_buf_mask": basin_buf_mask,
        "riparian_ring_mask": riparian_ring_mask,
        "pixel_inclusion_rule": "pixel_center_in_polygon (shapely.contains_xy)",
    }


def compute_boundary_uncertainty(
    water_mask: np.ndarray,
    pixel_area_m2: float = 100.0,
) -> Dict[str, float]:
    """
    Quantify 10m mixed-pixel shoreline edge uncertainty (Module D9, F13).
    Boundary pixels are water pixels 4-adjacent to at least one non-water pixel.
    Each shoreline pixel carries +/- 0.5 pixel uncertainty (~50 m^2); total
    boundary uncertainty assuming independent/correlated shoreline error bounds
    is reported as both standard edge error sqrt(N_edge) * 0.5 * px_area and
    conservative linear half-pixel bound N_edge * 0.5 * px_area.
    """
    m = water_mask.astype(bool)
    n_water = int(m.sum())
    area_m2 = float(n_water * pixel_area_m2)
    if n_water == 0:
        return {
            "water_pixels": 0,
            "boundary_pixels": 0,
            "area_m2": 0.0,
            "edge_uncertainty_rss_m2": 0.0,
            "edge_uncertainty_bound_m2": 0.0,
            "edge_uncertainty_pct": 0.0,
        }

    up = np.pad(m[:-1, :], ((1, 0), (0, 0)), constant_values=False)
    dn = np.pad(m[1:, :], ((0, 1), (0, 0)), constant_values=False)
    lt = np.pad(m[:, :-1], ((0, 0), (1, 0)), constant_values=False)
    rt = np.pad(m[:, 1:], ((0, 0), (0, 1)), constant_values=False)
    interior = m & up & dn & lt & rt
    boundary = m & ~interior
    n_edge = int(boundary.sum())

    half_px = 0.5 * pixel_area_m2
    rss_err = float(np.sqrt(n_edge) * half_px)
    lin_bound = float(n_edge * half_px)
    pct_err = float((rss_err / area_m2) * 100.0) if area_m2 > 0 else 0.0

    return {
        "water_pixels": n_water,
        "boundary_pixels": n_edge,
        "area_m2": round(area_m2, 1),
        "edge_uncertainty_rss_m2": round(rss_err, 1),
        "edge_uncertainty_bound_m2": round(lin_bound, 1),
        "edge_uncertainty_pct": round(pct_err, 2),
    }


"""
Empirical Ground-Truth Validation Module.
Parses field GPS perimeter tracks (.gpx / coordinates), projects to metric UTM CRS,
calculates physical ground surface area via Shoelace/Shapely polygon geometry,
and computes percentage validation error against satellite-derived water masks.
"""

from pathlib import Path
from typing import Dict, List, Tuple, Union
import numpy as np
from shapely.geometry import Polygon
from pyproj import Transformer


def project_coordinates_to_utm(
    coords_wgs84: List[Tuple[float, float]],
    target_crs: str = "EPSG:32644",
) -> List[Tuple[float, float]]:
    """
    Project (longitude, latitude) coordinates from WGS84 (EPSG:4326) to a metric UTM projection.

    Parameters:
        coords_wgs84: List of (lon, lat) tuples in decimal degrees.
        target_crs: Target coordinate reference system (default: EPSG:32644 for UTM Zone 44N).

    Returns:
        List of (easting, northing) tuples in meters.
    """
    transformer = Transformer.from_crs("EPSG:4326", target_crs, always_xy=True)
    utm_coords = []
    for lon, lat in coords_wgs84:
        easting, northing = transformer.transform(lon, lat)
        utm_coords.append((easting, northing))
    return utm_coords


def calculate_polygon_area_m2(coords_utm: List[Tuple[float, float]]) -> float:
    """
    Compute 2D polygon area in square meters using Shapely geometry (Shoelace formula).
    """
    if len(coords_utm) < 3:
        raise ValueError(f"At least 3 vertices required to form a closed polygon. Got {len(coords_utm)}.")

    poly = Polygon(coords_utm)
    return float(poly.area)


def parse_gpx_to_utm_polygon(
    gpx_path: Union[str, Path],
    target_crs: str = "EPSG:32644",
) -> Tuple[Polygon, float]:
    """
    Parse a field .gpx track file into a metric UTM Shapely Polygon and return area in m^2.
    """
    path = Path(gpx_path)
    if not path.is_file():
        raise FileNotFoundError(f"GPX file not found: {gpx_path}")

    coords_wgs84 = []
    try:
        import gpxpy
        with open(path, "r", encoding="utf-8") as f:
            gpx = gpxpy.parse(f)
            for track in gpx.tracks:
                for segment in track.segments:
                    for pt in segment.points:
                        coords_wgs84.append((pt.longitude, pt.latitude))
    except ImportError:
        # Fallback basic XML parser if gpxpy is not yet installed
        import xml.etree.ElementTree as ET
        tree = ET.parse(path)
        root = tree.getroot()
        for elem in root.iter():
            if elem.tag.endswith("trkpt") or elem.tag.endswith("wpt"):
                lat = float(elem.attrib["lat"])
                lon = float(elem.attrib["lon"])
                coords_wgs84.append((lon, lat))

    if len(coords_wgs84) < 3:
        raise ValueError(f"Fewer than 3 track points found in {gpx_path}")

    utm_coords = project_coordinates_to_utm(coords_wgs84, target_crs=target_crs)
    poly = Polygon(utm_coords)
    return poly, float(poly.area)


def compute_ground_truth_validation(
    satellite_area_m2: float,
    ground_truth_area_m2: float,
    max_acceptable_error_pct: float = 15.0,
) -> Dict[str, Union[float, bool, str]]:
    """
    Compare satellite-derived water area against empirical ground-truth area.

    Parameters:
        satellite_area_m2: Surface area extracted from satellite imagery (m^2).
        ground_truth_area_m2: Physically measured GPS perimeter polygon area (m^2).
        max_acceptable_error_pct: Benchmark threshold (default: 15% due to 10m pixel edge effects).

    Returns:
        Dict containing:
            - absolute_error_m2: Absolute difference in m^2
            - percentage_error: Error percentage relative to ground truth
            - is_within_benchmark: Boolean flag (percentage_error <= max_acceptable_error_pct)
            - scientific_explanation: Defensible explanation for the NCSC viva
    """
    if ground_truth_area_m2 <= 0:
        raise ValueError("Ground-truth area must be greater than zero.")

    abs_err = abs(satellite_area_m2 - ground_truth_area_m2)
    pct_err = (abs_err / ground_truth_area_m2) * 100.0
    within_bench = bool(pct_err <= max_acceptable_error_pct)

    explanation = (
        f"Satellite area ({satellite_area_m2:,.1f} m²) vs. Ground Truth ({ground_truth_area_m2:,.1f} m²) "
        f"yields a discrepancy of {abs_err:,.1f} m² ({pct_err:.2f}%). "
    )

    if within_bench:
        explanation += (
            f"This is within the acceptable {max_acceptable_error_pct}% margin, attributable to "
            f"10m Sentinel-2 mixed-pixel edge effects along the shallow shoreline boundary."
        )
    else:
        explanation += (
            f"Exceeds the {max_acceptable_error_pct}% margin. Potential causes include temporal lag "
            f"between satellite pass and field walk, dense floating weed mats, or steep waterline slopes."
        )

    return {
        "satellite_area_m2": float(satellite_area_m2),
        "ground_truth_area_m2": float(ground_truth_area_m2),
        "absolute_error_m2": float(abs_err),
        "percentage_error": float(pct_err),
        "is_within_benchmark": within_bench,
        "max_acceptable_error_pct": max_acceptable_error_pct,
        "scientific_explanation": explanation,
    }

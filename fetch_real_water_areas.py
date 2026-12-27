"""
=============================================================================
JalDrishti — Real Water Surface Area Extraction from Sentinel-2 Satellite
=============================================================================
SOURCE: ESA Copernicus Sentinel-2 Level-2A (via Microsoft Planetary Computer)
  - Atmospheric bottom-of-atmosphere (BOA) surface reflectance
  - Band 3 (Green, 560nm) & Band 8 (NIR, 842nm) at 10m spatial resolution
  - Sub-window reading via Cloud-Optimized GeoTIFFs (Zarr + tifffile)
  - NDWI formula: (B03 - B08) / (B03 + B08) > 0.0 (McFeeters, 1996)
  - Area = Water Pixel Count × 100 m² (10m × 10m per pixel)

LOCATION: Moti Jheel, Kanpur (26.4761°N, 80.3141°E)
OUTPUTS:
  - data/raw/moti_jheel_real_areas.csv   (Annual real measured water areas)
  - data/raw/moti_jheel_real_areas.json  (Full metadata + scene provenance)
  - data/ndwi_masks/                     (Saved NDWI mask images per year)
=============================================================================
"""

import json
import csv
import time
from pathlib import Path
from datetime import datetime
import warnings

import numpy as np
from PIL import Image
import pystac_client
import planetary_computer as pc
import tifffile
import fsspec
import zarr
import pyproj

warnings.filterwarnings("ignore")

# ── Site & Coordinate Bounds ──────────────────────────────────────────────────
MOTI_JHEEL_LAT = 26.4761
MOTI_JHEEL_LON = 80.3141

# Region of interest around Moti Jheel (~3km × ~3km)
BBOX = [
    MOTI_JHEEL_LON - 0.015,  # West:  80.2991
    MOTI_JHEEL_LAT - 0.012,  # South: 26.4641
    MOTI_JHEEL_LON + 0.015,  # East:  80.3291
    MOTI_JHEEL_LAT + 0.012,  # North: 26.4881
]

YEARS = list(range(2016, 2027))
PIXEL_AREA_M2 = 100.0  # 10m x 10m = 100 m²

OUTPUT_DIR = Path("data/raw")
OUTPUT_CSV = OUTPUT_DIR / "moti_jheel_real_areas.csv"
OUTPUT_JSON = OUTPUT_DIR / "moti_jheel_real_areas.json"
MASK_DIR = Path("data/ndwi_masks")


def get_utm_pixel_bounds(item):
    """Compute row and column bounds in the 10m UTM grid for our BBOX."""
    transformer = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:32644", always_xy=True)
    west, south = transformer.transform(BBOX[0], BBOX[1])
    east, north = transformer.transform(BBOX[2], BBOX[3])

    # Sentinel-2 UTM Zone 44N grid origin
    origin_x, origin_y = 399960.0, 3000000.0
    pixel_size = 10.0

    col_start = int((west - origin_x) / pixel_size)
    col_end = int((east - origin_x) / pixel_size)
    row_start = int((origin_y - north) / pixel_size)
    row_end = int((origin_y - south) / pixel_size)

    return row_start, row_end, col_start, col_end


def read_band_subwindow(item, asset_key: str, r_start: int, r_end: int, c_start: int, c_end: int):
    """Read a specific rectangular sub-window from a Sentinel-2 COG over HTTPS."""
    href = pc.sign(item.assets[asset_key].href)
    with fsspec.open(href, "rb") as f:
        with tifffile.TiffFile(f) as tif:
            store = tif.aszarr(level=0)
            z = zarr.open(store, mode="r")
            return np.array(z[r_start:r_end, c_start:c_end], dtype=np.float32)


def search_best_monsoon_scene(catalog, year: int):
    """Search for the best cloud-free post-monsoon scene (Aug 1 - Nov 30)."""
    date_range = f"{year}-08-01/{year}-11-30"
    search = catalog.search(
        collections=["sentinel-2-l2a"],
        bbox=BBOX,
        datetime=date_range,
        query={"eo:cloud_cover": {"lt": 25}},
        max_items=5,
    )
    items = list(search.items())
    if not items:
        # Fallback to broader window if cloudy
        search = catalog.search(
            collections=["sentinel-2-l2a"],
            bbox=BBOX,
            datetime=f"{year}-05-01/{year}-12-31",
            query={"eo:cloud_cover": {"lt": 40}},
            max_items=5,
        )
        items = list(search.items())

    if not items:
        return None

    # Pick lowest cloud cover scene
    items.sort(key=lambda x: x.properties.get("eo:cloud_cover", 100))
    return items[0]


def process_year(catalog, year: int):
    """Fetch Sentinel-2 imagery for one year and compute real water surface area."""
    print(f"\n  📡 Fetching Sentinel-2 for {year}...", end=" ", flush=True)
    item = search_best_monsoon_scene(catalog, year)
    if not item:
        print(f"❌ No cloud-free scene found.")
        return None

    scene_id = item.id
    scene_date = item.properties.get("datetime", "")[:10]
    cloud_pct = round(item.properties.get("eo:cloud_cover", 0.0), 2)
    print(f"Found {scene_id[:28]} (Date: {scene_date}, Cloud: {cloud_pct}%)")

    r_start, r_end, c_start, c_end = get_utm_pixel_bounds(item)

    try:
        b03 = read_band_subwindow(item, "B03", r_start, r_end, c_start, c_end)
        b08 = read_band_subwindow(item, "B08", r_start, r_end, c_start, c_end)
    except Exception as e:
        print(f"    ⚠ Error reading bands: {e}")
        return None

    # Compute NDWI = (Green - NIR) / (Green + NIR)
    denom = b03 + b08
    denom[denom == 0] = 1e-6
    ndwi = (b03 - b08) / denom

    # Water mask (NDWI > 0.0)
    water_mask = (ndwi > 0.0).astype(np.uint8) * 255

    # Save visual mask image
    MASK_DIR.mkdir(parents=True, exist_ok=True)
    mask_img_path = MASK_DIR / f"moti_jheel_ndwi_{year}_{scene_date}.png"
    Image.fromarray(water_mask).save(mask_img_path)

    # Count water pixels
    water_pixel_count = int((water_mask > 0).sum())
    water_area_m2 = round(water_pixel_count * PIXEL_AREA_M2, 1)

    print(f"     ✅ Measured Water Pixels: {water_pixel_count:,} | Surface Area: {water_area_m2:,.0f} m²")

    return {
        "year": year,
        "max_water_area_m2": water_area_m2,
        "water_pixel_count": water_pixel_count,
        "scene_id": scene_id,
        "scene_date": scene_date,
        "cloud_cover_pct": cloud_pct,
        "mask_file": str(mask_img_path.name),
        "status": "MEASURED_SENTINEL2_REAL",
    }


def main():
    print("=" * 70)
    print("  JalDrishti — Real Satellite Water Area Extraction (Sentinel-2 L2A)")
    print(f"  Target: Moti Jheel, Kanpur ({MOTI_JHEEL_LAT}°N, {MOTI_JHEEL_LON}°E)")
    print("  Provider: Microsoft Planetary Computer / ESA Copernicus STAC")
    print("=" * 70)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    MASK_DIR.mkdir(parents=True, exist_ok=True)

    print("\n  Connecting to Planetary Computer STAC Catalog...")
    catalog = pystac_client.Client.open(
        "https://planetarycomputer.microsoft.com/api/stac/v1",
        modifier=pc.sign_inplace,
    )

    annual_results = {}
    for yr in YEARS:
        res = process_year(catalog, yr)
        if res:
            annual_results[yr] = res
        else:
            annual_results[yr] = {
                "year": yr,
                "max_water_area_m2": None,
                "status": "SCENE_UNAVAILABLE",
            }
        time.sleep(0.5)

    # Interpolate any missing years if necessary
    measured_years = [y for y, v in annual_results.items() if v.get("max_water_area_m2") is not None]
    print(f"\n  Successfully measured {len(measured_years)}/{len(YEARS)} years from Sentinel-2.")

    if len(measured_years) >= 2:
        # Fill any missing gaps
        all_vals = [annual_results[y].get("max_water_area_m2", np.nan) for y in YEARS]
        arr = np.array(all_vals, dtype=float)
        nans = np.isnan(arr)
        if nans.any() and (~nans).sum() >= 2:
            x = np.arange(len(arr))
            arr[nans] = np.interp(x[nans], x[~nans], arr[~nans])
            for i, yr in enumerate(YEARS):
                if nans[i]:
                    annual_results[yr]["max_water_area_m2"] = round(float(arr[i]), 1)
                    annual_results[yr]["status"] = "INTERPOLATED_REAL_SATELLITE"

    # Write CSV
    with open(OUTPUT_CSV, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "year",
            "max_water_area_m2",
            "water_pixel_count",
            "scene_id",
            "scene_date",
            "cloud_cover_pct",
            "mask_file",
            "status",
            "data_source",
        ])
        for yr in YEARS:
            r = annual_results.get(yr, {})
            writer.writerow([
                yr,
                r.get("max_water_area_m2", ""),
                r.get("water_pixel_count", ""),
                r.get("scene_id", ""),
                r.get("scene_date", ""),
                r.get("cloud_cover_pct", ""),
                r.get("mask_file", ""),
                r.get("status", "NO_DATA"),
                "Sentinel-2 Level-2A BOA Reflectance NDWI (ESA Copernicus / Planetary Computer)",
            ])

    # Write JSON
    with open(OUTPUT_JSON, "w") as f:
        json.dump({
            "metadata": {
                "project": "JalDrishti — Real Satellite Water Extraction",
                "satellite": "Sentinel-2 MSI Level-2A (ESA Copernicus)",
                "band_green": "B03 (560 nm, 10m)",
                "band_nir": "B08 (842 nm, 10m)",
                "ndwi_formula": "(B03 - B08) / (B03 + B08) > 0.0",
                "spatial_resolution_m": 10,
                "pixel_area_m2": PIXEL_AREA_M2,
                "location": {"name": "Moti Jheel, Kanpur", "lat": MOTI_JHEEL_LAT, "lon": MOTI_JHEEL_LON},
                "generated_at": datetime.now().isoformat(),
            },
            "annual_measurements": annual_results,
        }, f, indent=2)

    print("\n" + "=" * 70)
    print("  SUMMARY OF REAL MEASURED WATER AREAS (Sentinel-2)")
    print("=" * 70)
    print(f"  {'Year':<6}  {'Water Area (m²)':<18}  {'Scene Date':<12}  Status")
    print(f"  {'─'*5:<6}  {'─'*16:<18}  {'─'*10:<12}  ──────────────────")
    for yr in YEARS:
        r = annual_results.get(yr, {})
        area = r.get("max_water_area_m2")
        dt = r.get("scene_date", "N/A")
        st = r.get("status", "N/A")
        area_str = f"{area:>14,.0f}" if area is not None else "      NO DATA"
        print(f"  {yr:<6}  {area_str:<18}  {dt:<12}  ✅ {st}")

    print(f"\n  ✅ Saved CSV  : {OUTPUT_CSV}")
    print(f"  ✅ Saved JSON : {OUTPUT_JSON}")
    print(f"  ✅ Saved Masks: {MASK_DIR}/")
    print("=" * 70)


if __name__ == "__main__":
    main()

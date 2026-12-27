"""
=============================================================================
JalDrishti — Multi-Band, Multi-Season, Polygon-Clipped Sentinel-2 L2A,
Landsat C2 L2 & JRC GSW Extraction Pipeline
=============================================================================
SOURCES:
  1. ESA Copernicus Sentinel-2 L2A (Microsoft Planetary Computer STAC)
     - Bands: B02, B03, B04, B08 (10m) + B11, B12, SCL (20m upsampled to 10m)
     - ESA Processing Baseline >= 04.00 (-0.1 reflectance offset) harmonized
     - Pixel-level SCL cloud/shadow/nodata masking
     - Clipped strictly to OSM Moti Jheel Twin Reservoirs (ways 33099232, 33099233)
     - Multi-scene seasonal median compositing (Pre-Monsoon MAM & Post-Monsoon OND)
     - Computes NDWI, MNDWI, AWEI_sh + 250m riparian NDVI & NDBI
  2. JRC Global Surface Water (jrc-gsw via Planetary Computer STAC)
  3. USGS Landsat Collection 2 Level-2 (landsat-c2-l2) cross-sensor validation

OUTPUTS:
  - data/raw/moti_jheel_real_areas.csv
  - data/raw/moti_jheel_real_areas.json
  - data/processed/moti_jheel_seasonal_composites.npz
  - data/processed/cross_sensor_validation.json
  - data/ndwi_masks/*.png
=============================================================================
"""

import csv
import json
import time
import warnings
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import aiohttp
import fsspec
import numpy as np
import planetary_computer as pc
import pystac_client
import tifffile
import zarr
from PIL import Image
from pyproj import Transformer
from shapely import contains_xy
from shapely.geometry import Polygon, shape
from shapely.ops import unary_union

from jaldrishti.config import load_config
from jaldrishti.preprocessing.cloud_mask import mask_s2_clouds_scl
from jaldrishti.preprocessing.spectral_indices import (
    compute_awei_sh,
    compute_mndwi,
    compute_ndbi,
    compute_ndvi,
    compute_ndwi,
    harmonize_s2_l2a_reflectance,
)

warnings.filterwarnings("ignore")

GEOJSON_PATH = Path("data/ground_truth/moti_jheel_osm_boundary.geojson")
RAW_CSV = Path("data/raw/moti_jheel_real_areas.csv")
RAW_JSON = Path("data/raw/moti_jheel_real_areas.json")
PROC_DIR = Path("data/processed")
COMP_NPZ = PROC_DIR / "moti_jheel_seasonal_composites.npz"
CROSS_JSON = PROC_DIR / "cross_sensor_validation.json"
MASK_DIR = Path("data/ndwi_masks")


def load_osm_polygons_utm(target_crs: str = "EPSG:32644") -> Dict[str, Any]:
    """Load South, North, and Combined Moti Jheel polygons projected to UTM."""
    if not GEOJSON_PATH.is_file():
        import fetch_lake_boundary_osm
        fetch_lake_boundary_osm.main()

    with open(GEOJSON_PATH, "r", encoding="utf-8") as f:
        gj = json.load(f)

    tr = Transformer.from_crs("EPSG:4326", target_crs, always_xy=True)

    def _to_utm(geom_dict):
        g = shape(geom_dict)
        if g.geom_type == "Polygon":
            return Polygon([tr.transform(x, y) for x, y in g.exterior.coords])
        elif g.geom_type == "MultiPolygon":
            return unary_union([Polygon([tr.transform(x, y) for x, y in p.exterior.coords]) for p in g.geoms])
        raise ValueError(f"Unsupported geometry type: {g.geom_type}")

    polys = {}
    for feat in gj["features"]:
        comp = feat["properties"]["compartment"]
        polys[comp] = _to_utm(feat["geometry"])

    return polys


def build_study_grid_and_masks(polys: Dict[str, Any], basin_buf_m: float = 10.0, riparian_buf_m: float = 250.0) -> Dict[str, Any]:
    """Construct canonical 10m UTM grid spanning Moti Jheel + riparian ring."""
    basin = polys["combined_basin"]
    basin_buf = basin.buffer(basin_buf_m)
    riparian_outer = basin.buffer(riparian_buf_m)
    riparian_ring = riparian_outer.difference(basin_buf)

    # Align grid to standard Sentinel-2 UTM 10m pixel boundaries (multiple of 10m)
    minx, miny, maxx, maxy = riparian_outer.bounds
    gx0 = np.floor(minx / 10.0) * 10.0
    gx1 = np.ceil(maxx / 10.0) * 10.0
    gy0 = np.floor(miny / 10.0) * 10.0
    gy1 = np.ceil(maxy / 10.0) * 10.0

    # Ensure even dimensions for clean 20m alignment
    nx = int(round((gx1 - gx0) / 10.0))
    ny = int(round((gy1 - gy0) / 10.0))
    if nx % 2 != 0:
        nx += 1
    if ny % 2 != 0:
        ny += 1

    xs = gx0 + (np.arange(nx) + 0.5) * 10.0
    ys = gy1 - (np.arange(ny) + 0.5) * 10.0
    XX, YY = np.meshgrid(xs, ys)

    return {
        "gx0": float(gx0),
        "gy1": float(gy1),
        "nx": nx,
        "ny": ny,
        "xs": xs,
        "ys": ys,
        "south_mask": contains_xy(polys["south_compartment"], XX, YY),
        "north_mask": contains_xy(polys["north_compartment"], XX, YY),
        "basin_mask": contains_xy(basin, XX, YY),
        "basin_buf_mask": contains_xy(basin_buf, XX, YY),
        "riparian_ring_mask": contains_xy(riparian_ring, XX, YY),
        "south_area_vector_m2": float(polys["south_compartment"].area),
        "north_area_vector_m2": float(polys["north_compartment"].area),
        "basin_area_vector_m2": float(basin.area),
    }


def _get_item_transform(item, asset_key: str) -> Tuple[float, float, float, float]:
    """Read affine transform (px_w, ox, px_h, oy) from STAC item metadata."""
    tf = item.assets[asset_key].extra_fields.get("proj:transform")
    if tf and len(tf) >= 6:
        return float(tf[0]), float(tf[2]), float(tf[4]), float(tf[5])
    # Fallback via GeoTIFF tags if STAC proj:transform absent
    href = pc.sign(item.assets[asset_key].href)
    with fsspec.open(
        href, "rb", block_size=262144,
        client_kwargs={"timeout": aiohttp.ClientTimeout(total=30)},
    ) as f:
        with tifffile.TiffFile(f) as tif:
            gt = tif.geotiff_metadata
            scale = gt["ModelPixelScale"]
            tie = gt["ModelTiepoint"]
            return float(scale[0]), float(tie[3]), -float(scale[1]), float(tie[4])


def _read_s2_band_on_grid(args) -> Tuple[str, np.ndarray]:
    """Read a Sentinel-2 band aligned dynamically to the canonical study grid."""
    item, key, grid, is_20m = args
    px_w, ox, px_h, oy = _get_item_transform(item, key)
    step = abs(px_w)

    # Compute row/col bounds in this asset's native raster
    c0 = int(round((grid["gx0"] - ox) / step))
    r0 = int(round((oy - grid["gy1"]) / step))
    if not is_20m:
        c1 = c0 + grid["nx"]
        r1 = r0 + grid["ny"]
    else:
        c0_20 = int(np.floor((grid["gx0"] - ox) / step))
        r0_20 = int(np.floor((oy - grid["gy1"]) / step))
        c1_20 = int(np.ceil((grid["gx0"] + grid["nx"] * 10.0 - ox) / step))
        r1_20 = int(np.ceil((oy - (grid["gy1"] - grid["ny"] * 10.0)) / step))

    href = pc.sign(item.assets[key].href)
    with fsspec.open(
        href, "rb", block_size=262144,
        client_kwargs={"timeout": aiohttp.ClientTimeout(total=30)},
    ) as f:
        with tifffile.TiffFile(f) as tif:
            z = zarr.open(tif.aszarr(level=0), mode="r")
            if not is_20m:
                arr = np.array(z[r0:r1, c0:c1])
            else:
                arr20 = np.array(z[r0_20:r1_20, c0_20:c1_20])
                up = np.repeat(np.repeat(arr20, 2, axis=0), 2, axis=1)
                # Align exact offset to canonical 10m origin
                off_x = int(round((grid["gx0"] - (ox + c0_20 * step)) / 10.0))
                off_y = int(round(((oy - r0_20 * step) - grid["gy1"]) / 10.0))
                arr = up[off_y:off_y + grid["ny"], off_x:off_x + grid["nx"]]

    if key == "SCL":
        return key, arr.astype(np.uint8)

    pb = item.properties.get("s2:processing_baseline")
    rb = item.assets[key].extra_fields.get("raster:bands")
    return key, harmonize_s2_l2a_reflectance(arr, processing_baseline=pb, raster_bands_meta=rb)


def fetch_scene_bands(item, grid: Dict[str, Any]) -> Dict[str, np.ndarray]:
    """Fetch B02, B03, B04, B08, B11, B12, SCL concurrently for a single STAC item."""
    tasks = [
        (item, "B02", grid, False),
        (item, "B03", grid, False),
        (item, "B04", grid, False),
        (item, "B08", grid, False),
        (item, "B11", grid, True),
        (item, "B12", grid, True),
        (item, "SCL", grid, True),
    ]
    with ThreadPoolExecutor(max_workers=7) as ex:
        return dict(ex.map(_read_s2_band_on_grid, tasks))


def search_season_scenes(catalog, bbox: List[float], year: int, months: List[int], max_cloud: int) -> List[Any]:
    """Search Sentinel-2 L2A scenes in a given year and month window, sorted by cloud cover."""
    m_start = f"{year}-{months[0]:02d}-01"
    last_m = months[-1]
    end_day = 31 if last_m in (1, 3, 5, 7, 8, 10, 12) else 30
    m_end = f"{year}-{last_m:02d}-{end_day:02d}"
    search = catalog.search(
        collections=["sentinel-2-l2a"],
        bbox=bbox,
        datetime=f"{m_start}/{m_end}",
        query={"eo:cloud_cover": {"lt": max_cloud}},
        max_items=10,
    )
    items = list(search.items())
    items.sort(key=lambda it: it.properties.get("eo:cloud_cover", 100.0))
    return items


def build_seasonal_composite(
    catalog,
    bbox: List[float],
    grid: Dict[str, Any],
    year: int,
    season_name: str,
    months: List[int],
    max_cloud: int = 25,
    min_clear_frac: float = 0.90,
    max_scenes_per_composite: int = 2,
) -> Optional[Dict[str, Any]]:
    """Build a cloud-masked median composite for a year/season and compute all metrics."""
    items = search_season_scenes(catalog, bbox, year, months, max_cloud)
    if not items:
        return None

    band_keys = ["B02", "B03", "B04", "B08", "B11", "B12"]
    accepted_stacks: Dict[str, List[np.ndarray]] = {k: [] for k in band_keys}
    accepted_scls: List[np.ndarray] = []
    used_scenes = []

    for it in items:
        if len(used_scenes) >= max_scenes_per_composite:
            break
        try:
            bands = fetch_scene_bands(it, grid)
        except Exception as exc:
            print(f"      ⚠ Skipping scene {it.id[:26]}: {exc}")
            continue

        clear_mask = mask_s2_clouds_scl(bands["SCL"], exclude_nodata=True)
        aoi_clear = float(clear_mask[grid["basin_buf_mask"]].mean())
        if aoi_clear < min_clear_frac:
            continue

        for k in band_keys:
            arr = bands[k].copy()
            arr[~clear_mask] = np.nan
            accepted_stacks[k].append(arr)
        accepted_scls.append(bands["SCL"])

        used_scenes.append({
            "scene_id": it.id,
            "date": it.properties.get("datetime", "")[:10],
            "cloud_cover_pct": round(float(it.properties.get("eo:cloud_cover", 0.0)), 3),
            "processing_baseline": str(it.properties.get("s2:processing_baseline", "")),
            "aoi_clear_fraction": round(aoi_clear, 4),
        })

    if not used_scenes:
        return None

    comp = {}
    for k in band_keys:
        comp[k] = np.nanmedian(np.stack(accepted_stacks[k], axis=0), axis=0)
    valid_px = ~np.isnan(comp["B03"]) & ~np.isnan(comp["B08"]) & ~np.isnan(comp["B11"])

    ndwi = compute_ndwi(comp["B03"], comp["B08"])
    mndwi = compute_mndwi(comp["B03"], comp["B11"])
    awei = compute_awei_sh(comp["B02"], comp["B03"], comp["B08"], comp["B11"], comp["B12"])
    ndvi = compute_ndvi(comp["B08"], comp["B04"])
    ndbi = compute_ndbi(comp["B11"], comp["B08"])

    w_ndwi = (ndwi > 0.0) & valid_px
    w_mndwi = (mndwi > 0.0) & valid_px
    w_awei = (awei > 0.0) & valid_px

    px_area = 100.0
    m_south = grid["south_mask"]
    m_north = grid["north_mask"]
    m_basin = grid["basin_mask"]
    m_buf = grid["basin_buf_mask"]
    m_ring = grid["riparian_ring_mask"] & valid_px

    # Riparian environmental indicators
    rip_ndvi_vals = ndvi[m_ring]
    rip_ndbi_vals = ndbi[m_ring]

    metrics = {
        "year": year,
        "season": season_name,
        "n_scenes_composited": len(used_scenes),
        "scene_dates": ";".join(s["date"] for s in used_scenes),
        "scene_ids": ";".join(s["scene_id"] for s in used_scenes),
        "mean_cloud_pct": round(float(np.mean([s["cloud_cover_pct"] for s in used_scenes])), 3),
        "aoi_clear_fraction": round(float(valid_px[m_buf].mean()), 4),
        # Strictly inside OSM twin reservoirs
        "basin_ndwi_m2": round(float((w_ndwi & m_basin).sum() * px_area), 1),
        "basin_mndwi_m2": round(float((w_mndwi & m_basin).sum() * px_area), 1),
        "basin_awei_m2": round(float((w_awei & m_basin).sum() * px_area), 1),
        # Basin + 10m shoreline edge buffer
        "buf10_ndwi_m2": round(float((w_ndwi & m_buf).sum() * px_area), 1),
        "buf10_mndwi_m2": round(float((w_mndwi & m_buf).sum() * px_area), 1),
        "buf10_awei_m2": round(float((w_awei & m_buf).sum() * px_area), 1),
        # Compartment breakdown (South vs North)
        "south_mndwi_m2": round(float((w_mndwi & m_south).sum() * px_area), 1),
        "north_mndwi_m2": round(float((w_mndwi & m_north).sum() * px_area), 1),
        "south_awei_m2": round(float((w_awei & m_south).sum() * px_area), 1),
        "north_awei_m2": round(float((w_awei & m_north).sum() * px_area), 1),
        # Riparian 250m ring LULC indicators
        "riparian_mean_ndvi": round(float(np.nanmean(rip_ndvi_vals)), 4),
        "riparian_veg_pct": round(float((rip_ndvi_vals > 0.25).mean() * 100.0), 2),
        "riparian_mean_ndbi": round(float(np.nanmean(rip_ndbi_vals)), 4),
        "riparian_built_pct": round(float((rip_ndbi_vals > 0.0).mean() * 100.0), 2),
        "scenes": used_scenes,
    }

    return {
        "metrics": metrics,
        "bands": comp,
        "scl_first": accepted_scls[0],
        "masks": {
            "ndwi": w_ndwi & m_buf,
            "mndwi": w_mndwi & m_buf,
            "awei": w_awei & m_buf,
        },
    }


def save_visual_mask(comp: Dict[str, np.ndarray], water_mask: np.ndarray, grid: Dict[str, Any], out_path: Path) -> None:
    """Save side-by-side diagnostic PNG (True Color RGB | MNDWI Water Mask inside OSM Basin)."""
    rgb = np.stack([comp["B04"], comp["B03"], comp["B02"]], axis=-1)
    rgb = np.nan_to_num(rgb, nan=0.0)
    rgb_u8 = np.clip(rgb * 3.5 * 255.0, 0, 255).astype(np.uint8)

    overlay = rgb_u8.copy()
    # Highlight detected water inside basin_buf in cyan, basin outline in yellow
    overlay[water_mask] = [0, 210, 255]
    # Border pixels of basin_mask
    bm = grid["basin_mask"]
    edge = bm & ~(
        np.roll(bm, 1, 0) & np.roll(bm, -1, 0) & np.roll(bm, 1, 1) & np.roll(bm, -1, 1)
    )
    overlay[edge] = [255, 220, 0]

    side = np.concatenate([rgb_u8, overlay], axis=1)
    im = Image.fromarray(side).resize((side.shape[1] * 4, side.shape[0] * 4), Image.Resampling.NEAREST)
    im.save(out_path)


def evaluate_jrc_and_landsat(catalog, bbox: List[float], grid: Dict[str, Any], s2_post_by_year: Dict[int, Dict[str, Any]]) -> Dict[str, Any]:
    """Retrieve JRC GSW reference statistics and Landsat C2 L2 cross-sensor validation."""
    print("\n  📡 Extracting JRC Global Surface Water reference...")
    jrc_items = list(catalog.search(collections=["jrc-gsw"], bbox=bbox).items())
    jrc_summary = {}
    if jrc_items:
        jrc_it = jrc_items[0]
        # JRC tile 80E_30N: origin (80.0, 30.0), pixel scale 0.00025 deg
        tr = Transformer.from_crs("EPSG:32644", "EPSG:4326", always_xy=True)
        # Map canonical grid centers to JRC row/col
        lon_grid, lat_grid = tr.transform(
            np.broadcast_to(grid["xs"][None, :], (grid["ny"], grid["nx"])),
            np.broadcast_to(grid["ys"][:, None], (grid["ny"], grid["nx"])),
        )
        jrc_arrays = {}
        for key in ["occurrence", "seasonality", "recurrence", "extent"]:
            href = pc.sign(jrc_it.assets[key].href)
            with fsspec.open(
                href, "rb", block_size=262144,
                client_kwargs={"timeout": aiohttp.ClientTimeout(total=30)},
            ) as f:
                with tifffile.TiffFile(f) as tif:
                    gt = tif.geotiff_metadata
                    ox_deg, oy_deg = float(gt["ModelTiepoint"][3]), float(gt["ModelTiepoint"][4])
                    dx_deg, dy_deg = float(gt["ModelPixelScale"][0]), float(gt["ModelPixelScale"][1])
                    cols = np.floor((lon_grid - ox_deg) / dx_deg).astype(int)
                    rows = np.floor((oy_deg - lat_grid) / dy_deg).astype(int)
                    r0, r1 = int(rows.min()), int(rows.max()) + 1
                    c0, c1 = int(cols.min()), int(cols.max()) + 1
                    z = zarr.open(tif.aszarr(level=0), mode="r")
                    sub = np.array(z[r0:r1, c0:c1])
                    jrc_arrays[key] = sub[rows - r0, cols - c0]

        m_basin = grid["basin_mask"]
        occ = jrc_arrays["occurrence"]
        ext = jrc_arrays["extent"]
        seas = jrc_arrays["seasonality"]
        jrc_summary = {
            "jrc_tile_id": jrc_it.id,
            "basin_extent_m2": round(float((ext[m_basin] > 0).sum() * 100.0), 1),
            "basin_permanent_occ50_m2": round(float((occ[m_basin] >= 50).sum() * 100.0), 1),
            "basin_max_occurrence_pct": int(occ[m_basin].max()),
            "basin_mean_occurrence_pct": round(float(occ[m_basin].mean()), 2),
            "basin_max_seasonality_months": int(seas[m_basin].max()),
        }
        print(f"     ✓ JRC GSW Basin Extent: {jrc_summary['basin_extent_m2']:,.0f} m² | Max Occurrence: {jrc_summary['basin_max_occurrence_pct']}%")

    # Landsat C2 L2 cross-sensor check for 2022–2026 post-monsoon
    print("  📡 Extracting Landsat 8/9 C2 L2 post-monsoon cross-sensor validation (2022–2026)...")
    ls_comparisons = []
    tr_utm = Transformer.from_crs("EPSG:32644", "EPSG:32644", always_xy=True)  # identity check

    for yr in range(2022, 2027):
        if yr not in s2_post_by_year:
            continue
        ls_search = catalog.search(
            collections=["landsat-c2-l2"],
            bbox=bbox,
            datetime=f"{yr}-10-01/{yr}-12-31",
            query={"eo:cloud_cover": {"lt": 15}},
            max_items=5,
        )
        ls_items = sorted(list(ls_search.items()), key=lambda x: x.properties.get("eo:cloud_cover", 100))
        if not ls_items:
            continue
        ls_it = ls_items[0]
        try:
            # Read Landsat 30m bands mapped onto canonical 10m grid centers
            px_w, ox, px_h, oy = _get_item_transform(ls_it, "green")
            step = abs(px_w)  # 30m
            cols_ls = np.floor((grid["xs"][None, :] - ox) / step).astype(int)
            rows_ls = np.floor((oy - grid["ys"][:, None]) / step).astype(int)
            r0, r1 = int(rows_ls.min()), int(rows_ls.max()) + 1
            c0, c1 = int(cols_ls.min()), int(cols_ls.max()) + 1

            def _read_ls(key):
                href = pc.sign(ls_it.assets[key].href)
                with fsspec.open(
                    href, "rb", block_size=262144,
                    client_kwargs={"timeout": aiohttp.ClientTimeout(total=30)},
                ) as f:
                    with tifffile.TiffFile(f) as tif:
                        z = zarr.open(tif.aszarr(level=0), mode="r")
                        sub = np.array(z[r0:r1, c0:c1])
                        return sub[rows_ls - r0, cols_ls - c0]

            with ThreadPoolExecutor(max_workers=4) as ex:
                res_ls = dict(zip(["green", "nir08", "swir16", "qa_pixel"], ex.map(_read_ls, ["green", "nir08", "swir16", "qa_pixel"])))

            qa = res_ls["qa_pixel"]
            # Landsat C2 QA_PIXEL: bit 1=Dilated Cloud, 2=Cirrus, 3=Cloud, 4=Cloud Shadow
            ls_clear = (qa & ((1 << 1) | (1 << 2) | (1 << 3) | (1 << 4))) == 0
            g = np.clip(res_ls["green"].astype(np.float64) * 0.0000275 - 0.2, 0.0, None)
            n = np.clip(res_ls["nir08"].astype(np.float64) * 0.0000275 - 0.2, 0.0, None)
            s1 = np.clip(res_ls["swir16"].astype(np.float64) * 0.0000275 - 0.2, 0.0, None)

            ls_ndwi = compute_ndwi(g, n)
            ls_mndwi = compute_mndwi(g, s1)
            m_buf = grid["basin_buf_mask"] & ls_clear
            ls_mndwi_m2 = round(float(((ls_mndwi > 0.0) & m_buf).sum() * 100.0), 1)
            ls_ndwi_m2 = round(float(((ls_ndwi > 0.0) & m_buf).sum() * 100.0), 1)
            s2_mndwi_m2 = s2_post_by_year[yr]["buf10_mndwi_m2"]
            ls_comparisons.append({
                "year": yr,
                "landsat_scene_id": ls_it.id,
                "landsat_date": ls_it.properties.get("datetime", "")[:10],
                "landsat_mndwi_m2": ls_mndwi_m2,
                "landsat_ndwi_m2": ls_ndwi_m2,
                "sentinel2_mndwi_m2": s2_mndwi_m2,
                "abs_diff_m2": round(abs(ls_mndwi_m2 - s2_mndwi_m2), 1),
            })
            print(f"     • {yr}: Landsat MNDWI={ls_mndwi_m2:,.0f} m² vs S2 MNDWI={s2_mndwi_m2:,.0f} m² (diff={abs(ls_mndwi_m2 - s2_mndwi_m2):,.0f} m²)")
        except Exception as exc:
            print(f"     ⚠ Landsat {yr} skipped: {exc}")

    return {"jrc_gsw": jrc_summary, "landsat_cross_sensor": ls_comparisons}


def main() -> None:
    t_start = time.time()
    cfg = load_config("config.yaml")
    start_yr = int(cfg.remote_sensing.start_date[:4])
    end_yr = int(cfg.remote_sensing.end_date[:4])
    years = list(range(start_yr, end_yr + 1))

    print("=" * 78)
    print("  JalDrishti — Multi-Band Polygon-Clipped Remote Sensing Pipeline")
    print(f"  Site: {cfg.site.name} ({cfg.site.latitude}°N, {cfg.site.longitude}°E) | {start_yr}–{end_yr}")
    print("=" * 78)

    RAW_CSV.parent.mkdir(parents=True, exist_ok=True)
    PROC_DIR.mkdir(parents=True, exist_ok=True)
    MASK_DIR.mkdir(parents=True, exist_ok=True)

    polys = load_osm_polygons_utm(cfg.ground_truth.target_crs)
    grid = build_study_grid_and_masks(
        polys,
        basin_buf_m=cfg.site.basin_buffer_m,
        riparian_buf_m=cfg.site.riparian_buffer_m,
    )
    print(
        f"  Grid: {grid['ny']}x{grid['nx']} px (10m) | "
        f"South={grid['south_mask'].sum()} px | North={grid['north_mask'].sum()} px | "
        f"Basin={grid['basin_mask'].sum()} px ({grid['basin_area_vector_m2']:,.0f} m² vector) | "
        f"Buf10={grid['basin_buf_mask'].sum()} px | Riparian={grid['riparian_ring_mask'].sum()} px"
    )

    bbox = [
        cfg.site.longitude - 0.008,
        cfg.site.latitude - 0.006,
        cfg.site.longitude + 0.008,
        cfg.site.latitude + 0.006,
    ]
    catalog = pystac_client.Client.open(cfg.remote_sensing.stac_endpoint, modifier=pc.sign_inplace)

    records: List[Dict[str, Any]] = []
    post_by_year: Dict[int, Dict[str, Any]] = {}
    npz_payload: Dict[str, np.ndarray] = {
        "south_mask": grid["south_mask"],
        "north_mask": grid["north_mask"],
        "basin_mask": grid["basin_mask"],
        "basin_buf_mask": grid["basin_buf_mask"],
        "riparian_ring_mask": grid["riparian_ring_mask"],
        "xs_utm": grid["xs"],
        "ys_utm": grid["ys"],
    }

    seasons = [
        ("pre_monsoon", cfg.remote_sensing.pre_monsoon_months),
        ("post_monsoon", cfg.remote_sensing.post_monsoon_months),
    ]

    for yr in years:
        for s_name, s_months in seasons:
            print(f"  📡 {yr} [{s_name}]...", end=" ", flush=True)
            res = build_seasonal_composite(
                catalog, bbox, grid, yr, s_name, s_months,
                max_cloud=cfg.remote_sensing.max_cloud_percentage,
                min_clear_frac=cfg.remote_sensing.min_clear_pixel_fraction,
            )
            if not res:
                print("❌ No clear scenes")
                continue

            m = res["metrics"]
            records.append(m)
            if s_name == "post_monsoon":
                post_by_year[yr] = m
                save_visual_mask(
                    res["bands"], res["masks"]["awei"], grid,
                    MASK_DIR / f"moti_jheel_post_{yr}_{m['scene_dates'].split(';')[0]}.png"
                )

            # Store 6-band composite stack (6, H, W) in NPZ for downstream ML & validation
            stack = np.stack([res["bands"][k] for k in ["B02", "B03", "B04", "B08", "B11", "B12"]], axis=0).astype(np.float32)
            npz_payload[f"{yr}_{s_name}_bands"] = stack
            npz_payload[f"{yr}_{s_name}_scl"] = res["scl_first"]

            print(
                f"✅ {m['n_scenes_composited']} scenes ({m['scene_dates']}) | "
                f"Basin[NDWI={m['basin_ndwi_m2']:,.0f}, MNDWI={m['basin_mndwi_m2']:,.0f}, AWEI={m['basin_awei_m2']:,.0f}] | "
                f"Buf10[AWEI={m['buf10_awei_m2']:,.0f}]"
            )

    # Save seasonal composites NPZ
    np.savez_compressed(COMP_NPZ, **npz_payload)

    # Write rich CSV (one row per year/season, plus primary post-monsoon compatibility)
    fieldnames = [
        "year", "season", "n_scenes_composited", "scene_dates", "scene_ids",
        "mean_cloud_pct", "aoi_clear_fraction",
        "basin_ndwi_m2", "basin_mndwi_m2", "basin_awei_m2",
        "buf10_ndwi_m2", "buf10_mndwi_m2", "buf10_awei_m2",
        "south_mndwi_m2", "north_mndwi_m2", "south_awei_m2", "north_awei_m2",
        "riparian_mean_ndvi", "riparian_veg_pct", "riparian_mean_ndbi", "riparian_built_pct",
    ]
    with open(RAW_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for rec in records:
            writer.writerow({k: rec[k] for k in fieldnames})

    with open(RAW_JSON, "w", encoding="utf-8") as f:
        json.dump({
            "metadata": {
                "project": "JalDrishti — Polygon-Clipped Multi-Spectral Sentinel-2 L2A Extraction",
                "satellite": "Sentinel-2 MSI Level-2A (ESA Copernicus / Microsoft Planetary Computer)",
                "radiometric_harmonization": "ESA PB >= 04.00 (-0.1 reflectance offset applied)",
                "cloud_masking": "Pixel-level SCL masking excluding [0, 1, 3, 8, 9, 10, 11]",
                "spatial_clipping": "OSM Twin Reservoirs (ways 33099232, 33099233) + 10m edge buffer + 250m riparian ring",
                "indices": ["NDWI", "MNDWI", "AWEI_sh", "NDVI", "NDBI"],
                "generated_at": datetime.now(timezone.utc).isoformat(),
            },
            "records": records,
        }, f, indent=2)

    # Cross-sensor & JRC GSW validation
    cross_val = evaluate_jrc_and_landsat(catalog, bbox, grid, post_by_year)
    with open(CROSS_JSON, "w", encoding="utf-8") as f:
        json.dump(cross_val, f, indent=2)

    elapsed = time.time() - t_start
    print(f"\n  ✓ Saved CSV       : {RAW_CSV} ({len(records)} seasonal records)")
    print(f"  ✓ Saved JSON      : {RAW_JSON}")
    print(f"  ✓ Saved Composites: {COMP_NPZ}")
    print(f"  ✓ Saved Cross-Val : {CROSS_JSON}")
    print(f"  ✓ Elapsed Time    : {elapsed:.1f} s")
    print("=" * 78)


if __name__ == "__main__":
    main()

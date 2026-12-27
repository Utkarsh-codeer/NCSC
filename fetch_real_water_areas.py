"""
=============================================================================
JalDrishti — Multi-Sensor Acquisition, Preprocessing & Cross-Sensor Pipeline
(Modules B, C, D, F-reference, J)
=============================================================================
SOURCES:
  1. ESA Copernicus Sentinel-2 L2A (Microsoft Planetary Computer STAC)
     - Bands: B02, B03, B04, B08 (10m) + B11, B12, SCL (20m -> 10m nearest)
     - ESA PB >= 04.00 (-0.1 reflectance offset) harmonized
     - Pixel-level SCL masking [0, 1, 3, 8, 9, 10, 11] excluded
     - Deduplicates by sensing date (no duplicate-date composites)
     - Records full candidate & accepted scene inventory (Module C15)
     - Computes AWEI_sh threshold sensitivity & mixed-pixel edge uncertainty
  2. Independent Multi-Sensor & Global Reference Layers:
     - Sentinel-1 C-band SAR RTC (sentinel-1-rtc, 10m VV/VH dB, 2016–2026 OND)
     - ESA WorldCover 10m (2020 & 2021)
     - Impact Observatory / Esri Annual LULC 10m (2017–2023)
     - USGS Landsat 8 & 9 C2 L2 (2022–2026 OND; excludes SLC-off LE07)
     - JRC Global Surface Water (jrc-gsw)
=============================================================================
"""

import argparse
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
from jaldrishti.spatial import (
    build_canonical_raster_masks,
    compute_boundary_uncertainty,
    load_validated_study_geometries,
)

warnings.filterwarnings("ignore")

GEOJSON_PATH = Path("data/ground_truth/moti_jheel_osm_boundary.geojson")
RAW_CSV = Path("data/raw/moti_jheel_real_areas.csv")
RAW_JSON = Path("data/raw/moti_jheel_real_areas.json")
INTERIM_DIR = Path("data/interim")
INV_JSON = INTERIM_DIR / "sentinel2_acquisition_inventory.json"
INV_CSV = INTERIM_DIR / "sentinel2_acquisition_inventory.csv"
PROC_DIR = Path("data/processed")
COMP_NPZ = PROC_DIR / "moti_jheel_seasonal_composites.npz"
REF_NPZ = PROC_DIR / "independent_reference_layers.npz"
CROSS_JSON = PROC_DIR / "cross_sensor_validation.json"
MASK_DIR = Path("data/ndwi_masks")

AWEI_THRESHOLDS = [-0.10, -0.05, 0.00, 0.05, 0.10]


def _fsspec_open(href: str):
    return fsspec.open(
        href, "rb", block_size=262144,
        client_kwargs={"timeout": aiohttp.ClientTimeout(total=25)},
    )


def _get_asset_transform(item, asset_key: str) -> Tuple[float, float, float, float, Optional[int]]:
    """Read affine transform (px_w, ox, px_h, oy) and EPSG from STAC or GeoTIFF metadata."""
    ef = item.assets[asset_key].extra_fields
    tf = ef.get("proj:transform")
    epsg = ef.get("proj:epsg") or item.properties.get("proj:epsg")
    if tf and len(tf) >= 6:
        return float(tf[0]), float(tf[2]), float(tf[4]), float(tf[5]), int(epsg) if epsg else None

    href = pc.sign(item.assets[asset_key].href)
    with _fsspec_open(href) as f:
        with tifffile.TiffFile(f) as tif:
            gt = tif.geotiff_metadata
            scale = gt["ModelPixelScale"]
            tie = gt["ModelTiepoint"]
            gt_epsg = gt.get("ProjectedCSTypeGeoKey") or gt.get("GeographicTypeGeoKey")
            return float(scale[0]), float(tie[3]), -float(scale[1]), float(tie[4]), int(gt_epsg) if gt_epsg else None


def _read_s2_band_on_grid(args) -> Tuple[str, np.ndarray, Dict[str, Any]]:
    """Read Sentinel-2 band aligned dynamically to canonical UTM 10m grid."""
    item, key, grid, is_20m = args
    px_w, ox, px_h, oy, epsg = _get_asset_transform(item, key)
    step = abs(px_w)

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
    with _fsspec_open(href) as f:
        with tifffile.TiffFile(f) as tif:
            z = zarr.open(tif.aszarr(level=0), mode="r")
            if not is_20m:
                arr = np.array(z[r0:r1, c0:c1])
            else:
                arr20 = np.array(z[r0_20:r1_20, c0_20:c1_20])
                up = np.repeat(np.repeat(arr20, 2, axis=0), 2, axis=1)
                off_x = int(round((grid["gx0"] - (ox + c0_20 * step)) / 10.0))
                off_y = int(round(((oy - r0_20 * step) - grid["gy1"]) / 10.0))
                arr = up[off_y:off_y + grid["ny"], off_x:off_x + grid["nx"]]

    rb = item.assets[key].extra_fields.get("raster:bands")
    pb = item.properties.get("s2:processing_baseline")
    meta = {
        "epsg": epsg,
        "transform": [px_w, ox, px_h, oy],
        "scale": float(rb[0].get("scale", 0.0001)) if rb else 0.0001,
        "offset": float(rb[0].get("offset", -0.1 if (pb and float(pb) >= 4.0) else 0.0)) if rb else (-0.1 if (pb and float(pb) >= 4.0) else 0.0),
    }
    if key == "SCL":
        return key, arr.astype(np.uint8), meta

    return key, harmonize_s2_l2a_reflectance(arr, processing_baseline=pb, raster_bands_meta=rb), meta


def fetch_scene_bands(item, grid: Dict[str, Any]) -> Tuple[Dict[str, np.ndarray], Dict[str, Any]]:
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
        results = list(ex.map(_read_s2_band_on_grid, tasks))
    bands = {k: arr for k, arr, _ in results}
    metas = {k: m for k, _, m in results}
    return bands, metas


def search_season_scenes_dedup(catalog, bbox: List[float], year: int, months: List[int], max_cloud: int) -> Tuple[List[Any], List[Dict[str, Any]]]:
    """Query S2 L2A scenes in [months], deduplicate by sensing date (picking lowest cloud cover)."""
    m_start = f"{year}-{months[0]:02d}-01"
    last_m = months[-1]
    end_day = 31 if last_m in (1, 3, 5, 7, 8, 10, 12) else 30
    m_end = f"{year}-{last_m:02d}-{end_day:02d}"

    search = catalog.search(
        collections=["sentinel-2-l2a"],
        bbox=bbox,
        datetime=f"{m_start}/{m_end}",
        query={"eo:cloud_cover": {"lt": max_cloud}},
        max_items=20,
    )
    all_items = list(search.items())
    all_items.sort(key=lambda it: it.properties.get("eo:cloud_cover", 100.0))

    by_date: Dict[str, Any] = {}
    dup_skipped: List[Dict[str, Any]] = []
    for it in all_items:
        dt_str = it.properties.get("datetime", "")[:10]
        if dt_str not in by_date:
            by_date[dt_str] = it
        else:
            dup_skipped.append({
                "scene_id": it.id,
                "sensing_date": dt_str,
                "processing_baseline": str(it.properties.get("s2:processing_baseline", "")),
                "eo_cloud_cover": round(float(it.properties.get("eo:cloud_cover", 0.0)), 3),
                "accepted": False,
                "rejection_reason": f"duplicate_date_kept_{by_date[dt_str].id}",
            })
    unique_items = sorted(by_date.values(), key=lambda it: it.properties.get("eo:cloud_cover", 100.0))
    return unique_items, dup_skipped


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
) -> Tuple[Optional[Dict[str, Any]], List[Dict[str, Any]]]:
    """Build cloud-masked median composite across distinct sensing dates and log acquisition inventory."""
    unique_items, inv_records = search_season_scenes_dedup(catalog, bbox, year, months, max_cloud)
    for rec in inv_records:
        rec["year"] = year
        rec["season"] = season_name

    if not unique_items:
        return None, inv_records

    band_keys = ["B02", "B03", "B04", "B08", "B11", "B12"]
    accepted_stacks: Dict[str, List[np.ndarray]] = {k: [] for k in band_keys}
    accepted_scls: List[np.ndarray] = []
    clear_masks: List[np.ndarray] = []
    used_scenes = []

    for it in unique_items:
        dt_str = it.properties.get("datetime", "")[:10]
        pb_str = str(it.properties.get("s2:processing_baseline", ""))
        cloud_val = round(float(it.properties.get("eo:cloud_cover", 0.0)), 3)

        if len(used_scenes) >= max_scenes_per_composite:
            inv_records.append({
                "year": year,
                "season": season_name,
                "scene_id": it.id,
                "sensing_date": dt_str,
                "processing_baseline": pb_str,
                "eo_cloud_cover": cloud_val,
                "accepted": False,
                "rejection_reason": "composite_target_reached",
            })
            continue

        try:
            bands, metas = fetch_scene_bands(it, grid)
        except Exception as exc:
            inv_records.append({
                "year": year,
                "season": season_name,
                "scene_id": it.id,
                "sensing_date": dt_str,
                "processing_baseline": pb_str,
                "eo_cloud_cover": cloud_val,
                "accepted": False,
                "rejection_reason": f"read_error: {exc}",
            })
            continue

        scl = bands["SCL"]
        clear_mask = mask_s2_clouds_scl(scl, exclude_nodata=True)
        aoi_clear = float(clear_mask[grid["basin_buf_mask"]].mean())
        valid_px_aoi = int(clear_mask[grid["basin_buf_mask"]].sum())
        scl_vals, scl_cnts = np.unique(scl[grid["basin_buf_mask"]], return_counts=True)
        scl_hist = {int(k): int(v) for k, v in zip(scl_vals, scl_cnts)}

        accepted = bool(aoi_clear >= min_clear_frac)
        inv_entry = {
            "year": year,
            "season": season_name,
            "scene_id": it.id,
            "sensing_date": dt_str,
            "processing_baseline": pb_str,
            "eo_cloud_cover": cloud_val,
            "b03_scale": metas["B03"]["scale"],
            "b03_offset": metas["B03"]["offset"],
            "epsg": metas["B03"]["epsg"],
            "aoi_clear_fraction": round(aoi_clear, 4),
            "aoi_valid_pixels": valid_px_aoi,
            "aoi_total_pixels": int(grid["basin_buf_mask"].sum()),
            "scl_histogram_aoi": scl_hist,
            "accepted": accepted,
            "rejection_reason": None if accepted else f"aoi_clear_fraction_{aoi_clear:.3f}_lt_{min_clear_frac}",
        }
        inv_records.append(inv_entry)

        if not accepted:
            continue

        for k in band_keys:
            arr = bands[k].copy()
            arr[~clear_mask] = np.nan
            accepted_stacks[k].append(arr)
        accepted_scls.append(scl)
        clear_masks.append(clear_mask)
        used_scenes.append(inv_entry)

    if not used_scenes:
        return None, inv_records

    comp = {k: np.nanmedian(np.stack(accepted_stacks[k], axis=0), axis=0) for k in band_keys}
    valid_obs_count = np.sum(np.stack(clear_masks, axis=0).astype(np.uint8), axis=0)
    valid_px = ~np.isnan(comp["B03"]) & ~np.isnan(comp["B08"]) & ~np.isnan(comp["B11"])

    ndwi = compute_ndwi(comp["B03"], comp["B08"])
    mndwi = compute_mndwi(comp["B03"], comp["B11"])
    awei = compute_awei_sh(comp["B02"], comp["B03"], comp["B08"], comp["B11"], comp["B12"])
    ndvi = compute_ndvi(comp["B08"], comp["B04"])
    ndbi = compute_ndbi(comp["B11"], comp["B08"])

    px_area = grid["pixel_area_m2"]
    m_south = grid["south_mask"]
    m_north = grid["north_mask"]
    m_basin = grid["basin_mask"]
    m_buf = grid["basin_buf_mask"]
    m_ring = grid["riparian_ring_mask"] & valid_px

    w_awei_00 = (awei > 0.0) & valid_px
    w_mndwi_00 = (mndwi > 0.0) & valid_px
    w_ndwi_00 = (ndwi > 0.0) & valid_px

    unc_buf = compute_boundary_uncertainty(w_awei_00 & m_buf, pixel_area_m2=px_area)
    unc_basin = compute_boundary_uncertainty(w_awei_00 & m_basin, pixel_area_m2=px_area)

    sens_buf = {
        f"awei_thresh_{th:+.2f}".replace("+", "p").replace("-", "m").replace(".", ""): round(float(((awei > th) & valid_px & m_buf).sum() * px_area), 1)
        for th in AWEI_THRESHOLDS
    }

    rip_ndvi = ndvi[m_ring]
    rip_ndbi = ndbi[m_ring]

    metrics = {
        "year": year,
        "season": season_name,
        "n_distinct_dates": len(used_scenes),
        "low_scene_count_flag": bool(len(used_scenes) < 2),
        "scene_dates": ";".join(s["sensing_date"] for s in used_scenes),
        "scene_ids": ";".join(s["scene_id"] for s in used_scenes),
        "mean_cloud_pct": round(float(np.mean([s["eo_cloud_cover"] for s in used_scenes])), 3),
        "aoi_clear_fraction": round(float(valid_px[m_buf].mean()), 4),
        "basin_ndwi_m2": round(float((w_ndwi_00 & m_basin).sum() * px_area), 1),
        "basin_mndwi_m2": round(float((w_mndwi_00 & m_basin).sum() * px_area), 1),
        "basin_awei_m2": round(float((w_awei_00 & m_basin).sum() * px_area), 1),
        "buf10_ndwi_m2": round(float((w_ndwi_00 & m_buf).sum() * px_area), 1),
        "buf10_mndwi_m2": round(float((w_mndwi_00 & m_buf).sum() * px_area), 1),
        "buf10_awei_m2": round(float((w_awei_00 & m_buf).sum() * px_area), 1),
        "south_awei_m2": round(float((w_awei_00 & m_south).sum() * px_area), 1),
        "north_awei_m2": round(float((w_awei_00 & m_north).sum() * px_area), 1),
        "south_mndwi_m2": round(float((w_mndwi_00 & m_south).sum() * px_area), 1),
        "north_mndwi_m2": round(float((w_mndwi_00 & m_north).sum() * px_area), 1),
        "buf10_awei_edge_unc_rss_m2": unc_buf["edge_uncertainty_rss_m2"],
        "buf10_awei_edge_unc_bound_m2": unc_buf["edge_uncertainty_bound_m2"],
        "basin_awei_edge_unc_rss_m2": unc_basin["edge_uncertainty_rss_m2"],
        "riparian_mean_ndvi": round(float(np.nanmean(rip_ndvi)), 4),
        "riparian_veg_pct": round(float((rip_ndvi > 0.25).mean() * 100.0), 2),
        "riparian_mean_ndbi": round(float(np.nanmean(rip_ndbi)), 4),
        "riparian_built_pct": round(float((rip_ndbi > 0.0).mean() * 100.0), 2),
        **sens_buf,
    }

    return {
        "metrics": metrics,
        "bands": comp,
        "scl_first": accepted_scls[0],
        "valid_obs_count": valid_obs_count,
        "awei_mask_buf": w_awei_00 & m_buf,
    }, inv_records


def _sample_raster_on_utm_grid(href: str, ox: float, oy: float, dx: float, dy: float, target_x_grid: np.ndarray, target_y_grid: np.ndarray) -> np.ndarray:
    """Stream sub-window of any COG (in UTM or geographic coords) onto target_x_grid / target_y_grid."""
    cols = np.floor((target_x_grid - ox) / dx).astype(int)
    rows = np.floor((oy - target_y_grid) / dy).astype(int)
    r0, r1 = int(rows.min()), int(rows.max()) + 1
    c0, c1 = int(cols.min()), int(cols.max()) + 1
    with _fsspec_open(href) as f:
        with tifffile.TiffFile(f) as tif:
            z = zarr.open(tif.aszarr(level=0), mode="r")
            sub = np.array(z[r0:r1, c0:c1])
            return sub[rows - r0, cols - c0]


def fetch_independent_references(catalog, bbox: List[float], grid: Dict[str, Any], s2_post_by_year: Dict[int, Dict[str, Any]]) -> Tuple[Dict[str, Any], Dict[str, np.ndarray]]:
    """Fetch JRC GSW, ESA WorldCover, IO Annual LULC, Landsat 8/9 C2 L2, and Sentinel-1 RTC SAR."""
    ref_arrays: Dict[str, np.ndarray] = {}
    ny, nx = grid["ny"], grid["nx"]
    XX = np.broadcast_to(grid["xs"][None, :], (ny, nx))
    YY = np.broadcast_to(grid["ys"][:, None], (ny, nx))
    tr_wgs = Transformer.from_crs("EPSG:32644", "EPSG:4326", always_xy=True)
    LON_G, LAT_G = tr_wgs.transform(XX, YY)
    m_basin = grid["basin_mask"]
    m_buf = grid["basin_buf_mask"]

    # 1. JRC GSW
    print("\n  📡 Extracting JRC Global Surface Water (jrc-gsw, 1984–2020)...")
    jrc_summary = {}
    jrc_items = list(catalog.search(collections=["jrc-gsw"], bbox=bbox).items())
    if jrc_items:
        jit = jrc_items[0]
        for key in ["occurrence", "seasonality", "recurrence", "extent"]:
            href = pc.sign(jit.assets[key].href)
            with _fsspec_open(href) as f:
                with tifffile.TiffFile(f) as tif:
                    gt = tif.geotiff_metadata
                    ox_d, oy_d = float(gt["ModelTiepoint"][3]), float(gt["ModelTiepoint"][4])
                    dx_d, dy_d = float(gt["ModelPixelScale"][0]), float(gt["ModelPixelScale"][1])
            ref_arrays[f"jrc_{key}"] = _sample_raster_on_utm_grid(href, ox_d, oy_d, dx_d, dy_d, LON_G, LAT_G)
        occ = ref_arrays["jrc_occurrence"]
        ext = ref_arrays["jrc_extent"]
        seas = ref_arrays["jrc_seasonality"]
        jrc_summary = {
            "jrc_tile_id": jit.id,
            "temporal_coverage": "1984-2020 (v1.3)",
            "spatial_resolution_deg": 0.00025,
            "basin_extent_m2": round(float((ext[m_basin] > 0).sum() * 100.0), 1),
            "buf10_extent_m2": round(float((ext[m_buf] > 0).sum() * 100.0), 1),
            "basin_permanent_occ50_m2": round(float((occ[m_basin] >= 50).sum() * 100.0), 1),
            "basin_max_occurrence_pct": int(occ[m_basin].max()),
            "basin_max_seasonality_months": int(seas[m_basin].max()),
        }
        print(f"     ✓ JRC Basin Extent={jrc_summary['basin_extent_m2']:,.0f} m², Max Occ={jrc_summary['basin_max_occurrence_pct']}%")

    # 2. ESA WorldCover 10m (2020 & 2021; water class = 80)
    print("  📡 Extracting ESA WorldCover 10m (2020–2021)...")
    wc_summary = {}
    for wc_it in catalog.search(collections=["esa-worldcover"], bbox=bbox).items():
        yr = int(wc_it.properties["start_datetime"][:4])
        tf = wc_it.assets["map"].extra_fields["proj:transform"]
        href = pc.sign(wc_it.assets["map"].href)
        arr = _sample_raster_on_utm_grid(href, float(tf[2]), float(tf[5]), abs(float(tf[0])), abs(float(tf[4])), LON_G, LAT_G)
        ref_arrays[f"worldcover_{yr}"] = arr.astype(np.uint8)
        water_buf_m2 = round(float(((arr == 80) & m_buf).sum() * 100.0), 1)
        water_basin_m2 = round(float(((arr == 80) & m_basin).sum() * 100.0), 1)
        wc_summary[str(yr)] = {
            "item_id": wc_it.id,
            "basin_water_m2": water_basin_m2,
            "buf10_water_m2": water_buf_m2,
        }
        print(f"     • WorldCover {yr}: Basin={water_basin_m2:,.0f} m², Buf10={water_buf_m2:,.0f} m²")

    # 3. Impact Observatory / Esri Annual LULC 10m (2017–2023; water class = 1)
    print("  📡 Extracting IO/Esri Annual LULC 10m (2017–2023)...")
    io_summary = {}
    for io_it in sorted(catalog.search(collections=["io-lulc-annual-v02"], bbox=bbox).items(), key=lambda x: x.properties["start_datetime"]):
        yr = int(io_it.properties["start_datetime"][:4])
        href = pc.sign(io_it.assets["data"].href)
        with _fsspec_open(href) as f:
            with tifffile.TiffFile(f) as tif:
                gt = tif.geotiff_metadata
                ox_u, oy_u = float(gt["ModelTiepoint"][3]), float(gt["ModelTiepoint"][4])
                dx_u, dy_u = float(gt["ModelPixelScale"][0]), float(gt["ModelPixelScale"][1])
        arr = _sample_raster_on_utm_grid(href, ox_u, oy_u, dx_u, dy_u, XX, YY)
        ref_arrays[f"io_lulc_{yr}"] = arr.astype(np.uint8)
        w_buf = round(float(((arr == 1) & m_buf).sum() * 100.0), 1)
        w_bas = round(float(((arr == 1) & m_basin).sum() * 100.0), 1)
        io_summary[str(yr)] = {"item_id": io_it.id, "basin_water_m2": w_bas, "buf10_water_m2": w_buf}
        print(f"     • IO-LULC {yr}: Basin={w_bas:,.0f} m², Buf10={w_buf:,.0f} m²")

    # 4. Landsat 8 & 9 C2 L2 ONLY (2022–2026 OND)
    print("  📡 Extracting Landsat 8/9 C2 L2 (2022–2026 OND, excluding LE07)...")
    ls_comparisons = []
    for yr in range(2022, 2027):
        if yr not in s2_post_by_year:
            continue
        ls_items = sorted(
            list(catalog.search(
                collections=["landsat-c2-l2"],
                bbox=bbox,
                datetime=f"{yr}-10-01/{yr}-12-31",
                query={"platform": {"in": ["landsat-8", "landsat-9"]}, "eo:cloud_cover": {"lt": 15}},
                max_items=5,
            ).items()),
            key=lambda x: x.properties.get("eo:cloud_cover", 100.0),
        )
        if not ls_items:
            continue
        ls_it = ls_items[0]
        px_w, ox, px_h, oy, _ = _get_asset_transform(ls_it, "green")
        step = abs(px_w)

        def _rd_ls(key):
            return _sample_raster_on_utm_grid(pc.sign(ls_it.assets[key].href), ox, oy, step, step, XX, YY)

        with ThreadPoolExecutor(max_workers=4) as ex:
            g_r, n_r, s1_r, qa = list(ex.map(_rd_ls, ["green", "nir08", "swir16", "qa_pixel"]))

        ls_clear = (qa & ((1 << 1) | (1 << 2) | (1 << 3) | (1 << 4))) == 0
        g = np.clip(g_r.astype(np.float64) * 0.0000275 - 0.2, 0.0, None)
        n = np.clip(n_r.astype(np.float64) * 0.0000275 - 0.2, 0.0, None)
        s1 = np.clip(s1_r.astype(np.float64) * 0.0000275 - 0.2, 0.0, None)
        ls_mndwi = compute_mndwi(g, s1)
        ls_ndwi = compute_ndwi(g, n)
        w_ls = (ls_mndwi > 0.0) & ls_clear & m_buf
        ref_arrays[f"landsat_mndwi_mask_{yr}"] = w_ls.astype(np.uint8)
        ls_mndwi_m2 = round(float(w_ls.sum() * 100.0), 1)
        ls_ndwi_m2 = round(float(((ls_ndwi > 0.0) & ls_clear & m_buf).sum() * 100.0), 1)
        s2_mndwi_m2 = s2_post_by_year[yr]["buf10_mndwi_m2"]
        s2_awei_m2 = s2_post_by_year[yr]["buf10_awei_m2"]
        ls_comparisons.append({
            "year": yr,
            "landsat_scene_id": ls_it.id,
            "platform": ls_it.properties.get("platform"),
            "landsat_date": ls_it.properties.get("datetime", "")[:10],
            "landsat_mndwi_m2": ls_mndwi_m2,
            "landsat_ndwi_m2": ls_ndwi_m2,
            "sentinel2_mndwi_m2": s2_mndwi_m2,
            "sentinel2_awei_m2": s2_awei_m2,
            "diff_mndwi_m2": round(ls_mndwi_m2 - s2_mndwi_m2, 1),
        })
        print(f"     • {yr} ({ls_it.properties.get('platform')}, {ls_it.properties.get('datetime','')[:10]}): LS MNDWI={ls_mndwi_m2:,.0f} vs S2 MNDWI={s2_mndwi_m2:,.0f} m²")

    # 5. Sentinel-1 C-band SAR RTC (2016–2026 OND, 2-scene median VV/VH dB)
    print("  📡 Extracting Sentinel-1 C-band SAR RTC (2016–2026 OND)...")
    s1_records = []
    for yr in range(2016, 2027):
        s1_items = sorted(
            list(catalog.search(collections=["sentinel-1-rtc"], bbox=bbox, datetime=f"{yr}-10-01/{yr}-12-31", max_items=6).items()),
            key=lambda x: x.properties.get("datetime", ""),
            reverse=True,
        )
        vv_stack, vh_stack, s1_ids, s1_dates = [], [], [], []
        seen_dt = set()
        for sit in s1_items:
            dt = sit.properties.get("datetime", "")[:10]
            if dt in seen_dt:
                continue
            seen_dt.add(dt)
            if len(vv_stack) >= 2:
                break
            try:
                href_vv = pc.sign(sit.assets["vv"].href)
                href_vh = pc.sign(sit.assets["vh"].href)
                with _fsspec_open(href_vv) as f:
                    with tifffile.TiffFile(f) as tif:
                        gt = tif.geotiff_metadata
                        ox_s, oy_s = float(gt["ModelTiepoint"][3]), float(gt["ModelTiepoint"][4])
                        dx_s, dy_s = float(gt["ModelPixelScale"][0]), float(gt["ModelPixelScale"][1])
                vv_arr = _sample_raster_on_utm_grid(href_vv, ox_s, oy_s, dx_s, dy_s, XX, YY).astype(np.float64)
                vh_arr = _sample_raster_on_utm_grid(href_vh, ox_s, oy_s, dx_s, dy_s, XX, YY).astype(np.float64)
                vv_arr[vv_arr <= 0] = np.nan
                vh_arr[vh_arr <= 0] = np.nan
                vv_stack.append(10.0 * np.log10(vv_arr))
                vh_stack.append(10.0 * np.log10(vh_arr))
                s1_ids.append(sit.id)
                s1_dates.append(dt)
            except Exception:
                continue
        if vv_stack:
            vv_med = np.nanmedian(np.stack(vv_stack, axis=0), axis=0)
            vh_med = np.nanmedian(np.stack(vh_stack, axis=0), axis=0)
            ref_arrays[f"s1_vv_db_{yr}"] = vv_med.astype(np.float32)
            ref_arrays[f"s1_vh_db_{yr}"] = vh_med.astype(np.float32)
            # Standard C-band SAR open-water specular thresholds: VV < -16 dB or VH < -22 dB
            sar_water_vv16 = ((vv_med < -16.0) & m_buf).sum() * 100.0
            sar_water_vh22 = ((vh_med < -22.0) & m_buf).sum() * 100.0
            s1_records.append({
                "year": yr,
                "n_scenes": len(vv_stack),
                "scene_dates": ";".join(s1_dates),
                "scene_ids": ";".join(s1_ids),
                "sar_vv_lt_m16db_m2": round(float(sar_water_vv16), 1),
                "sar_vh_lt_m22db_m2": round(float(sar_water_vh22), 1),
                "south_vv_lt_m16db_m2": round(float(((vv_med < -16.0) & grid["south_mask"]).sum() * 100.0), 1),
                "north_vv_lt_m16db_m2": round(float(((vv_med < -16.0) & grid["north_mask"]).sum() * 100.0), 1),
            })
            print(f"     • S1 {yr} ({';'.join(s1_dates)}): VV<-16dB={sar_water_vv16:,.0f} m², VH<-22dB={sar_water_vh22:,.0f} m²")

    return {
        "jrc_gsw": jrc_summary,
        "esa_worldcover": wc_summary,
        "io_lulc_annual": io_summary,
        "landsat_cross_sensor": ls_comparisons,
        "sentinel1_sar_rtc": s1_records,
    }, ref_arrays


def main() -> None:
    parser = argparse.ArgumentParser(description="JalDrishti Multi-Sensor Water Extraction Pipeline")
    parser.add_argument("--skip-s2-if-cached", action="store_true", help="Reuse cached S2 composites if present")
    args = parser.parse_args()

    t_start = time.time()
    cfg = load_config("config.yaml")
    start_yr = int(cfg.remote_sensing.start_date[:4])
    end_yr = int(cfg.remote_sensing.end_date[:4])
    years = list(range(start_yr, end_yr + 1))

    print("=" * 78)
    print("  JalDrishti — Multi-Sensor Acquisition & Preprocessing Pipeline (Modules B-D, J)")
    print("=" * 78)

    for d in (RAW_CSV.parent, INTERIM_DIR, PROC_DIR, MASK_DIR):
        d.mkdir(parents=True, exist_ok=True)

    geoms = load_validated_study_geometries(
        GEOJSON_PATH,
        target_crs=cfg.ground_truth.target_crs,
        basin_buffer_m=cfg.site.basin_buffer_m,
        riparian_buffer_m=cfg.site.riparian_buffer_m,
    )
    grid = build_canonical_raster_masks(geoms, pixel_size_m=float(cfg.remote_sensing.pixel_resolution_m))

    bbox = [
        cfg.site.longitude - 0.008,
        cfg.site.latitude - 0.006,
        cfg.site.longitude + 0.008,
        cfg.site.latitude + 0.006,
    ]
    catalog = pystac_client.Client.open(cfg.remote_sensing.stac_endpoint, modifier=pc.sign_inplace)

    records: List[Dict[str, Any]] = []
    inventory_all: List[Dict[str, Any]] = []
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
            print(f"  📡 S2 {yr} [{s_name}]...", end=" ", flush=True)
            res, inv_recs = build_seasonal_composite(
                catalog, bbox, grid, yr, s_name, s_months,
                max_cloud=cfg.remote_sensing.max_cloud_percentage,
                min_clear_frac=cfg.remote_sensing.min_clear_pixel_fraction,
            )
            inventory_all.extend(inv_recs)
            if not res:
                print("❌ No clear scenes")
                continue

            m = res["metrics"]
            records.append(m)
            if s_name == "post_monsoon":
                post_by_year[yr] = m

            stack = np.stack([res["bands"][k] for k in ["B02", "B03", "B04", "B08", "B11", "B12"]], axis=0).astype(np.float32)
            npz_payload[f"{yr}_{s_name}_bands"] = stack
            npz_payload[f"{yr}_{s_name}_scl"] = res["scl_first"]
            npz_payload[f"{yr}_{s_name}_valid_obs"] = res["valid_obs_count"]
            print(f"✅ {m['n_distinct_dates']} distinct dates ({m['scene_dates']}) | Buf10 AWEI={m['buf10_awei_m2']:,.0f} ± {m['buf10_awei_edge_unc_rss_m2']:,.0f} m²")

    # Save acquisition inventory
    with open(INV_JSON, "w", encoding="utf-8") as f:
        json.dump({
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "total_candidate_records": len(inventory_all),
            "accepted_records": sum(1 for r in inventory_all if r.get("accepted")),
            "records": inventory_all,
        }, f, indent=2)

    inv_cols = ["year", "season", "scene_id", "sensing_date", "processing_baseline", "eo_cloud_cover", "aoi_clear_fraction", "accepted", "rejection_reason"]
    with open(INV_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=inv_cols)
        w.writeheader()
        for r in inventory_all:
            w.writerow({c: r.get(c, "") for c in inv_cols})

    np.savez_compressed(COMP_NPZ, **npz_payload)

    # Save S2 raw table
    fieldnames = list(records[0].keys())
    with open(RAW_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(records)

    with open(RAW_JSON, "w", encoding="utf-8") as f:
        json.dump({
            "metadata": {
                "satellite": "ESA Copernicus Sentinel-2 L2A (Microsoft Planetary Computer STAC)",
                "pixel_inclusion_rule": grid["pixel_inclusion_rule"],
                "radiometric_harmonization": "ESA PB >= 04.00 (-0.1 reflectance offset applied)",
                "cloud_masking": "SCL classes [0, 1, 3, 8, 9, 10, 11] excluded",
                "deduplication": "Deduplicated by sensing date (no duplicate-date composites)",
                "spatial_validation": geoms["validation_report"],
                "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            },
            "records": records,
        }, f, indent=2)

    # Fetch independent multi-sensor / reference datasets
    cross_val, ref_arrays = fetch_independent_references(catalog, bbox, grid, post_by_year)
    np.savez_compressed(REF_NPZ, **ref_arrays)
    with open(CROSS_JSON, "w", encoding="utf-8") as f:
        json.dump(cross_val, f, indent=2)

    print(f"\n  ✓ Acquisition Inventory : {INV_JSON} ({len(inventory_all)} candidate scenes logged)")
    print(f"  ✓ Seasonal Composites   : {COMP_NPZ}")
    print(f"  ✓ Independent References: {REF_NPZ}")
    print(f"  ✓ Elapsed Time          : {time.time() - t_start:.1f} s")
    print("=" * 78)


if __name__ == "__main__":
    main()

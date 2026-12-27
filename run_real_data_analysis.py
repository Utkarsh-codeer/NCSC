#!/usr/bin/env python3
"""
=============================================================================
JalDrishti — Production Statistical & Causal Analysis Pipeline
=============================================================================
Runs the complete statistical, change-point, seasonal, meteorological, and
compartment-level analysis on 100% REAL polygon-clipped data:
  - Sentinel-2 L2A multi-scene seasonal composites (Pre- & Post-Monsoon, 2016–2026)
  - NASA POWER MERRA-2 Meteorology (PRECTOTCORR, T2M, RH2M, 2016–2026)
  - OpenStreetMap Twin-Compartment Boundary (ways 33099232 & 33099233)
  - JRC Global Surface Water & Landsat C2 L2 Cross-Sensor Validation

Zero extrapolated points are included in hypothesis tests.
=============================================================================
"""

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

from jaldrishti.config import load_config
from jaldrishti.reporting.prevention_and_precaution_engine import generate_comprehensive_restoration_guide
from jaldrishti.reporting.societal_report_generator import generate_societal_dossier
from jaldrishti.statistics.change_point import compute_pettitt_test
from jaldrishti.statistics.future_projections import compute_future_projections
from jaldrishti.statistics.mann_kendall import (
    compute_mann_kendall_test,
    compute_modified_mann_kendall_hamed_rao,
    compute_seasonal_mann_kendall,
)
from jaldrishti.statistics.rainfall_correlation import (
    compute_multivariate_climate_analysis,
    correlate_water_with_rainfall,
)
from jaldrishti.statistics.sens_slope import compute_sens_slope
from jaldrishti.validation.ground_truth import compute_ground_truth_validation

S2_CSV = Path("data/raw/moti_jheel_real_areas.csv")
MET_CSV = Path("data/raw/kanpur_real_monsoon_rainfall.csv")
OSM_JSON = Path("data/ground_truth/moti_jheel_osm_data.json")
CROSS_JSON = Path("data/processed/cross_sensor_validation.json")
ML_JSON = Path("outputs/reports/ML_EVALUATION.json")
OUT_JSON = Path("outputs/reports/REAL_DATA_ANALYSIS.json")


def load_seasonal_records() -> Dict[str, Dict[int, Dict[str, Any]]]:
    data: Dict[str, Dict[int, Dict[str, Any]]] = {"pre_monsoon": {}, "post_monsoon": {}}
    with open(S2_CSV, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            yr = int(row["year"])
            season = row["season"]
            parsed = {k: float(v) if k not in ("year", "season", "n_scenes_composited", "scene_dates", "scene_ids") else v for k, v in row.items()}
            parsed["year"] = yr
            parsed["n_scenes_composited"] = int(row["n_scenes_composited"])
            data[season][yr] = parsed
    return data


def load_meteorology() -> Dict[int, Dict[str, float]]:
    met: Dict[int, Dict[str, float]] = {}
    with open(MET_CSV, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            yr = int(row["year"])
            met[yr] = {
                "jjas_mm": float(row["jjas_monsoon_total_mm"]),
                "pre_temp_c": float(row["pre_monsoon_temp_c"]),
                "jjas_temp_c": float(row["jjas_mean_temp_c"]),
                "post_temp_c": float(row["post_monsoon_temp_c"]),
                "pre_rh_pct": float(row["pre_monsoon_rh_pct"]),
                "jjas_rh_pct": float(row["jjas_mean_rh_pct"]),
                "post_rh_pct": float(row["post_monsoon_rh_pct"]),
            }
    return met


def main() -> None:
    cfg = load_config("config.yaml")
    s2 = load_seasonal_records()
    met = load_meteorology()

    with open(OSM_JSON, "r", encoding="utf-8") as f:
        osm_meta = json.load(f)["metadata"]
    mapped_basin_m2 = float(osm_meta["total_mapped_basin_area_m2"])

    cross_val = {}
    if CROSS_JSON.is_file():
        with open(CROSS_JSON, "r", encoding="utf-8") as f:
            cross_val = json.load(f)

    ml_eval = {}
    if ML_JSON.is_file():
        with open(ML_JSON, "r", encoding="utf-8") as f:
            ml_eval = json.load(f)

    post_years = sorted(s2["post_monsoon"].keys())
    pre_years = sorted(s2["pre_monsoon"].keys())
    common_years = sorted(set(post_years) & set(pre_years))

    # Primary water surface area indicator: AWEI_sh inside basin + 10m buffer (shadow-eliminated)
    post_awei = [s2["post_monsoon"][y]["buf10_awei_m2"] for y in post_years]
    post_mndwi = [s2["post_monsoon"][y]["buf10_mndwi_m2"] for y in post_years]
    post_ndwi = [s2["post_monsoon"][y]["buf10_ndwi_m2"] for y in post_years]
    post_south = [s2["post_monsoon"][y]["south_awei_m2"] for y in post_years]
    post_north = [s2["post_monsoon"][y]["north_awei_m2"] for y in post_years]
    pre_awei = [s2["pre_monsoon"][y]["buf10_awei_m2"] for y in pre_years]

    # Riparian 250m ring land-cover indices
    rip_ndbi_post = [s2["post_monsoon"][y]["riparian_mean_ndbi"] for y in post_years]
    rip_ndvi_post = [s2["post_monsoon"][y]["riparian_mean_ndvi"] for y in post_years]

    # Meteorology aligned to post_years
    rain_jjas = [met[y]["jjas_mm"] for y in post_years]
    temp_jjas = [met[y]["jjas_temp_c"] for y in post_years]
    rh_post = [met[y]["post_rh_pct"] for y in post_years]

    # 1. Mann-Kendall (Original + Hamed-Rao Autocorrelation Modified)
    mk_post_orig = compute_mann_kendall_test(post_awei, alpha=cfg.statistics.alpha)
    mk_post_hr = compute_modified_mann_kendall_hamed_rao(post_awei, alpha=cfg.statistics.alpha)
    mk_pre_hr = compute_modified_mann_kendall_hamed_rao(pre_awei, alpha=cfg.statistics.alpha)
    mk_south_hr = compute_modified_mann_kendall_hamed_rao(post_south, alpha=cfg.statistics.alpha)
    mk_north_hr = compute_modified_mann_kendall_hamed_rao(post_north, alpha=cfg.statistics.alpha)
    mk_ndbi = compute_modified_mann_kendall_hamed_rao(rip_ndbi_post, alpha=cfg.statistics.alpha)
    mk_ndvi = compute_modified_mann_kendall_hamed_rao(rip_ndvi_post, alpha=cfg.statistics.alpha)

    # 2. Seasonal Mann-Kendall (Pre-Monsoon + Post-Monsoon)
    seasonal_mk = compute_seasonal_mann_kendall(
        {
            "pre_monsoon": [s2["pre_monsoon"].get(y, {}).get("buf10_awei_m2", np.nan) for y in post_years],
            "post_monsoon": post_awei,
        },
        years=post_years,
        alpha=cfg.statistics.alpha,
    )

    # 3. Sen's Slope
    ss_post = compute_sens_slope(post_awei, time_intervals=post_years, baseline_area=post_awei[0])
    ss_pre = compute_sens_slope(pre_awei, time_intervals=pre_years, baseline_area=pre_awei[0])

    # 4. Pettitt Change-Point Test
    pettitt_post = compute_pettitt_test(post_awei, years=post_years, alpha=cfg.statistics.alpha)
    pettitt_pre = compute_pettitt_test(pre_awei, years=pre_years, alpha=cfg.statistics.alpha)

    # 5. Meteorological Coupling & Multivariate Regression
    rc_rain = correlate_water_with_rainfall(
        post_awei, rain_jjas, years=post_years,
        decoupling_r_threshold=cfg.statistics.decoupling_r_threshold,
        alpha=cfg.statistics.alpha,
    )
    multi_climate = compute_multivariate_climate_analysis(
        post_awei,
        {
            "jjas_rainfall_mm": rain_jjas,
            "jjas_mean_temp_c": temp_jjas,
            "post_monsoon_rh_pct": rh_post,
        },
        alpha=cfg.statistics.alpha,
    )

    # 6. Basin-bounded linear projection (with 95% CIs)
    fp = compute_future_projections(
        post_years, post_awei,
        target_future_years=list(range(2027, 2036)),
        max_capacity_m2=mapped_basin_m2,
    )

    # 7. Vector Reference Comparison (Latest 2026 Post-Monsoon vs OSM Mapped Basin Area)
    gt_comp = compute_ground_truth_validation(
        satellite_area_m2=post_awei[-1],
        ground_truth_area_m2=mapped_basin_m2,
        max_acceptable_error_pct=cfg.ground_truth.acceptable_error_pct,
    )

    # Print comprehensive console summary
    print("=" * 78)
    print("  JALDRISHTI — PRODUCTION REAL-DATA STATISTICAL ANALYSIS")
    print("=" * 78)
    print(f"  Post-Monsoon AWEI_sh ({post_years[0]}–{post_years[-1]}, n={len(post_years)}):")
    print(f"    • Original MK       : Z={mk_post_orig['z_score']:+.4f}, p={mk_post_orig['p_value']:.5f}, tau={mk_post_orig['tau']:+.4f}")
    print(f"    • Hamed-Rao Mod MK  : Z*={mk_post_hr['z_score_modified']:+.4f}, p*={mk_post_hr['p_value_modified']:.5f} (lag1_acf={mk_post_hr['lag1_rank_autocorr']})")
    print(f"    • Sen's Slope       : {ss_post['sens_slope']:+,.1f} m²/yr ({ss_post['annual_loss_pct']:+.2f}%/yr)")
    print(f"    • Pettitt Shift     : {pettitt_post['change_point_year']} (K={pettitt_post['k_statistic']:.0f}, p={pettitt_post['p_value']:.4f}; {pettitt_post['pre_regime_mean']:,.0f} → {pettitt_post['post_regime_mean']:,.0f} m²)")
    print(f"  Seasonal MK (Pre+Post): Z={seasonal_mk['z_score']:+.4f}, p={seasonal_mk['p_value']:.5f}, Seasonal Sen={seasonal_mk['seasonal_sens_slope']:+,.1f} m²/yr")
    print(f"  Compartments (AWEI_sh): South MK p*={mk_south_hr['p_value_modified']:.4f} | North MK p*={mk_north_hr['p_value_modified']:.4f}")
    print(f"  Riparian 250m Ring    : NDBI Z*={mk_ndbi['z_score_modified']:+.3f} (p*={mk_ndbi['p_value_modified']:.4f}) | NDVI Z*={mk_ndvi['z_score_modified']:+.3f} (p*={mk_ndvi['p_value_modified']:.4f})")
    print(f"  Rainfall Correlation  : r={rc_rain['pearson_r']:+.4f} (p={rc_rain['pearson_p_value']:.4f}), rho={rc_rain['spearman_rho']:+.4f}")
    print(f"  Multivariate Climate  : R²={multi_climate['multiple_ols_regression'].get('r_squared')}, Adj R²={multi_climate['multiple_ols_regression'].get('adjusted_r_squared')}, F p={multi_climate['multiple_ols_regression'].get('f_p_value')}")

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "site": {
            "name": cfg.site.name,
            "district": cfg.site.district,
            "state": cfg.site.state,
            "lat": cfg.site.latitude,
            "lon": cfg.site.longitude,
            "osm_mapped_basin_m2": mapped_basin_m2,
        },
        "data_sources": {
            "satellite": "ESA Copernicus Sentinel-2 L2A (Planetary Computer STAC, multi-scene seasonal median, SCL cloud-masked, PB>=04.00 harmonized, clipped to OSM twin reservoirs)",
            "meteorology": "NASA POWER MERRA-2 (PRECTOTCORR, T2M, RH2M)",
            "boundary": "OpenStreetMap Overpass API (ways 33099232 & 33099233, ODbL)",
            "cross_sensor": "JRC Global Surface Water + USGS Landsat Collection 2 L2",
        },
        "post_monsoon_series": {
            str(y): {
                "awei_buf10_m2": s2["post_monsoon"][y]["buf10_awei_m2"],
                "mndwi_buf10_m2": s2["post_monsoon"][y]["buf10_mndwi_m2"],
                "ndwi_buf10_m2": s2["post_monsoon"][y]["buf10_ndwi_m2"],
                "south_awei_m2": s2["post_monsoon"][y]["south_awei_m2"],
                "north_awei_m2": s2["post_monsoon"][y]["north_awei_m2"],
                "riparian_ndvi": s2["post_monsoon"][y]["riparian_mean_ndvi"],
                "riparian_ndbi": s2["post_monsoon"][y]["riparian_mean_ndbi"],
                "jjas_rainfall_mm": met[y]["jjas_mm"],
                "jjas_temp_c": met[y]["jjas_temp_c"],
                "post_rh_pct": met[y]["post_rh_pct"],
                "scenes": s2["post_monsoon"][y]["scene_dates"],
            }
            for y in post_years
        },
        "pre_monsoon_series": {
            str(y): {
                "awei_buf10_m2": s2["pre_monsoon"][y]["buf10_awei_m2"],
                "mndwi_buf10_m2": s2["pre_monsoon"][y]["buf10_mndwi_m2"],
                "ndwi_buf10_m2": s2["pre_monsoon"][y]["buf10_ndwi_m2"],
                "south_awei_m2": s2["pre_monsoon"][y]["south_awei_m2"],
                "north_awei_m2": s2["pre_monsoon"][y]["north_awei_m2"],
                "scenes": s2["pre_monsoon"][y]["scene_dates"],
            }
            for y in pre_years
        },
        "mann_kendall_post_monsoon": mk_post_hr,
        "mann_kendall_pre_monsoon": mk_pre_hr,
        "seasonal_mann_kendall": seasonal_mk,
        "compartment_trends": {"south": mk_south_hr, "north": mk_north_hr},
        "riparian_lulc_trends": {"ndbi": mk_ndbi, "ndvi": mk_ndvi},
        "sens_slope_post_monsoon": ss_post,
        "sens_slope_pre_monsoon": ss_pre,
        "pettitt_change_point_post": pettitt_post,
        "pettitt_change_point_pre": pettitt_pre,
        "rainfall_correlation": rc_rain,
        "multivariate_climate_analysis": multi_climate,
        "future_projections": fp,
        "vector_reference_comparison": gt_comp,
        "cross_sensor_validation": cross_val,
        "ml_evaluation_summary": ml_eval,
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    # Generate aligned data-driven Markdown dossiers
    generate_societal_dossier(
        site_info={"name": cfg.site.name, "district": cfg.site.district, "state": cfg.site.state},
        trend_results=mk_post_hr,
        slope_results=ss_post,
        rainfall_results=rc_rain,
        ground_truth_results=gt_comp,
        iks_metrics={"verified_field_data": False},
        output_path="outputs/reports/MOTI_JHEEL_CIVIC_ACTION_DOSSIER.md",
        change_point_results=pettitt_post,
    )
    generate_comprehensive_restoration_guide(
        site_name=cfg.site.name,
        district=cfg.site.district,
        state=cfg.site.state,
        coords=f"{cfg.site.latitude}°N, {cfg.site.longitude}°E",
        stats_data={**mk_post_hr, **ss_post},
        rainfall_data=rc_rain,
        projection_data=fp,
        output_path="outputs/reports/MOTI_JHEEL_PREVENTION_AND_PRECAUTION_GUIDE.md",
        change_point_data=pettitt_post,
    )

    print(f"\n  ✓ Saved full JSON report: {OUT_JSON}")
    print("=" * 78)


if __name__ == "__main__":
    main()

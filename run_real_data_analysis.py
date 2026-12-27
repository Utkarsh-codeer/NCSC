#!/usr/bin/env python3
"""
=============================================================================
JalDrishti — Verified Statistical, Sensitivity & Climate Analysis Pipeline
(Modules G, H, K, L1/L11)
=============================================================================
Strict scientific discipline (Module K):
  - OSM polygon area is labeled 'osm_mapped_basin_area_m2' (NEVER reservoir capacity).
  - No 2027-2035 future projections are emitted in primary outputs.
  - Uses 'annual_change_pct' (never 'annual_loss_pct' for positive trends).
  - No unsupported water-quality, pollution, biodiversity, or human management causal claims.
  - Emits central limitations register (outputs/reports/limitations_register.json).
  - Generates publication-ready CSV & Markdown tables directly from verified outputs.
=============================================================================
"""

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

from jaldrishti.config import load_config
from jaldrishti.statistics.change_point import compute_pettitt_test
from jaldrishti.statistics.mann_kendall import (
    apply_holm_bonferroni,
    compute_mann_kendall_test,
    compute_modified_mann_kendall_hamed_rao,
    compute_seasonal_mann_kendall,
)
from jaldrishti.statistics.rainfall_correlation import (
    compute_multivariate_climate_analysis,
    correlate_water_with_rainfall,
)
from jaldrishti.statistics.sens_slope import compute_sens_slope

S2_CSV = Path("data/raw/moti_jheel_real_areas.csv")
MET_CSV = Path("data/raw/kanpur_real_monsoon_rainfall.csv")
OSM_JSON = Path("data/ground_truth/moti_jheel_osm_data.json")
CROSS_JSON = Path("data/processed/cross_sensor_validation.json")
ML_JSON = Path("outputs/reports/ML_AND_VALIDATION_AUDIT.json")
OUT_JSON = Path("outputs/reports/REAL_DATA_ANALYSIS.json")
LIM_JSON = Path("outputs/reports/limitations_register.json")
TABLES_DIR = Path("outputs/tables")


def load_seasonal_records() -> Dict[str, Dict[int, Dict[str, Any]]]:
    data: Dict[str, Dict[int, Dict[str, Any]]] = {"pre_monsoon": {}, "post_monsoon": {}}
    str_cols = {"year", "season", "n_distinct_dates", "low_scene_count_flag", "scene_dates", "scene_ids"}
    with open(S2_CSV, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            yr = int(row["year"])
            season = row["season"]
            parsed: Dict[str, Any] = {}
            for k, v in row.items():
                if k in str_cols:
                    parsed[k] = v
                else:
                    parsed[k] = float(v)
            parsed["year"] = yr
            parsed["n_distinct_dates"] = int(row["n_distinct_dates"])
            parsed["low_scene_count_flag"] = row["low_scene_count_flag"].lower() == "true"
            data[season][yr] = parsed
    return data


def load_meteorology() -> Dict[int, Dict[str, float]]:
    met: Dict[int, Dict[str, float]] = {}
    with open(MET_CSV, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            yr = int(row["year"])
            met[yr] = {
                "jjas_mm": float(row["jjas_monsoon_total_mm"]),
                "jas_mm": float(row["jas_late_monsoon_mm"]),
                "on_mm": float(row["on_post_trans_mm"]),
                "hydro_mm": float(row["hydro_year_dec_nov_mm"]),
                "pre_temp_c": float(row["pre_monsoon_temp_c"]),
                "jjas_temp_c": float(row["jjas_mean_temp_c"]),
                "post_temp_c": float(row["post_monsoon_temp_c"]),
                "pre_rh_pct": float(row["pre_monsoon_rh_pct"]),
                "jjas_rh_pct": float(row["jjas_mean_rh_pct"]),
                "post_rh_pct": float(row["post_monsoon_rh_pct"]),
            }
    return met


def build_limitations_register() -> List[Dict[str, str]]:
    """Central Limitations Register (Module K10)."""
    return [
        {
            "id": "LIM-01",
            "category": "Field Validation",
            "severity": "Critical",
            "description": "No retrospective 2016–2026 in-situ DGPS perimeter walks, bathymetric depth soundings, or field water-quality measurements exist.",
        },
        {
            "id": "LIM-02",
            "category": "Reference Labels",
            "severity": "Critical",
            "description": "No manually photo-interpreted sub-meter commercial imagery labels exist yet; validation points (n=300) are generated and cross-product comparisons use ESA WorldCover, IO LULC, and Sentinel-1 SAR.",
        },
        {
            "id": "LIM-03",
            "category": "Spatial Resolution",
            "severity": "Moderate",
            "description": "Sentinel-2 10 m pixels (20 m SWIR upsampled to 10 m) introduce mixed-pixel boundary uncertainty along the narrow reservoir shoreline (~105 m width).",
        },
        {
            "id": "LIM-04",
            "category": "Boundary Definition",
            "severity": "Moderate",
            "description": "Spatial boundaries rely on OpenStreetMap vectors (ways 33099232, 33099233; ODbL), representing mapped basin footprint rather than bathymetric volume or legal cadastral limits.",
        },
        {
            "id": "LIM-05",
            "category": "Sample Size & Power",
            "severity": "Moderate",
            "description": "Eleven annual seasons (n=11) provide limited power for multivariate climate regression (df_resid=7) and small-sample autocorrelation adjustments (Hamed-Rao lag-2 deflation on riparian NDVI).",
        },
        {
            "id": "LIM-06",
            "category": "Causal Attribution",
            "severity": "Critical",
            "description": "Weak meteorological correlation does not by itself prove specific human management or encroachment mechanisms without documented engineering/municipal records.",
        },
        {
            "id": "LIM-07",
            "category": "Meteorological Scale",
            "severity": "Minor",
            "description": "NASA POWER MERRA-2 reanalysis (~0.5 deg x 0.625 deg) reflects regional Kanpur meteorology rather than localized micro-catchment rain gauges.",
        },
        {
            "id": "LIM-08",
            "category": "Social Data Excluded",
            "severity": "Resolved by Exclusion",
            "description": "Template community interview logs (data/interviews/iks_interviews.csv) lack verifiable consent/transcripts and are excluded from all analyses.",
        },
    ]


def write_publication_tables(
    post_years: List[int],
    s2: Dict[str, Dict[int, Dict[str, Any]]],
    met: Dict[int, Dict[str, float]],
    analysis: Dict[str, Any],
) -> None:
    """Generate machine-readable and Markdown publication tables strictly from verified data (Module L1, L11)."""
    TABLES_DIR.mkdir(parents=True, exist_ok=True)

    # Table 1: Annual & Seasonal Water Area + Uncertainty + Meteorology
    t1_csv = TABLES_DIR / "table1_annual_seasonal_water_areas.csv"
    t1_rows = []
    for y in post_years:
        po = s2["post_monsoon"][y]
        pr = s2["pre_monsoon"][y]
        m = met[y]
        t1_rows.append({
            "year": y,
            "pre_monsoon_dates": pr["scene_dates"],
            "pre_awei_buf10_m2": pr["buf10_awei_m2"],
            "pre_awei_unc_rss_m2": pr["buf10_awei_edge_unc_rss_m2"],
            "post_monsoon_dates": po["scene_dates"],
            "post_awei_buf10_m2": po["buf10_awei_m2"],
            "post_awei_unc_rss_m2": po["buf10_awei_edge_unc_rss_m2"],
            "post_awei_basin_only_m2": po["basin_awei_m2"],
            "post_south_awei_m2": po["south_awei_m2"],
            "post_north_awei_m2": po["north_awei_m2"],
            "post_mndwi_buf10_m2": po["buf10_mndwi_m2"],
            "post_ndwi_buf10_m2": po["buf10_ndwi_m2"],
            "jjas_rainfall_mm": m["jjas_mm"],
            "on_rainfall_mm": m["on_mm"],
            "hydro_year_rainfall_mm": m["hydro_mm"],
            "jjas_temp_c": m["jjas_temp_c"],
            "post_rh_pct": m["post_rh_pct"],
        })
    with open(t1_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(t1_rows[0].keys()))
        w.writeheader()
        w.writerows(t1_rows)

    # Table 2: Statistical Hypothesis & Sensitivity Summary
    t2_csv = TABLES_DIR / "table2_statistical_trends_and_sensitivity.csv"
    t2_rows = []
    for label, d in [
        ("Post-Monsoon AWEI_sh (buf10, primary)", analysis["mann_kendall_post_monsoon"]),
        ("Pre-Monsoon AWEI_sh (buf10)", analysis["mann_kendall_pre_monsoon"]),
        ("South Compartment Post-Monsoon", analysis["compartment_trends"]["south"]),
        ("North Compartment Post-Monsoon", analysis["compartment_trends"]["north"]),
        ("Riparian 250m Mean NDBI", analysis["riparian_lulc_trends"]["ndbi"]),
        ("Riparian 250m Mean NDVI", analysis["riparian_lulc_trends"]["ndvi"]),
    ]:
        holm = analysis["holm_bonferroni_primary_tests"].get(label, {})
        t2_rows.append({
            "series": label,
            "n": d["n_samples"],
            "mk_s": d["s_statistic"],
            "mk_tau": round(d["tau"], 4),
            "z_original": round(d["z_score"], 4),
            "p_original": round(d["p_value"], 6),
            "lag1_acf": d["lag1_rank_autocorr"],
            "z_hamed_rao": round(d["z_score_modified"], 4),
            "p_hamed_rao": round(d["p_value_modified"], 6),
            "p_conservative": round(d["p_value_conservative"], 6),
            "holm_adj_p": holm.get("holm_adjusted_p_value", ""),
            "sig_after_holm": holm.get("significant_after_holm", ""),
        })
    with open(t2_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(t2_rows[0].keys()))
        w.writeheader()
        w.writerows(t2_rows)

    # Table Markdown summary
    md_lines = [
        "# Publication Tables (Auto-Generated from Verified Pipeline Outputs)",
        f"**Generated (UTC):** {analysis['generated_at_utc']}",
        f"**Source JSON:** `{OUT_JSON}`\n",
        "## Table 1: Annual & Seasonal Surface Water Area (`AWEI_sh` > 0.0, `EPSG:32644`)",
        "| Year | Pre-Monsoon (m² ± edge) | Post-Monsoon (m² ± edge) | South Post (m²) | North Post (m²) | JJAS Rain (mm) | ON Rain (mm) |",
        "| :---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in t1_rows:
        md_lines.append(
            f"| {r['year']} | {r['pre_awei_buf10_m2']:,.0f} ± {r['pre_awei_unc_rss_m2']:,.0f} | "
            f"{r['post_awei_buf10_m2']:,.0f} ± {r['post_awei_unc_rss_m2']:,.0f} | "
            f"{r['post_south_awei_m2']:,.0f} | {r['post_north_awei_m2']:,.0f} | "
            f"{r['jjas_rainfall_mm']:.1f} | {r['on_rainfall_mm']:.1f} |"
        )
    md_lines.extend([
        "\n## Table 2: Non-Parametric Trend Tests & Holm-Bonferroni Adjustments",
        "| Series | Z (Orig) | p (Orig) | Z* (Hamed-Rao) | p* (HR) | p (Cons.) | Holm Adj p | Sig (Holm) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :---: |",
    ])
    for r in t2_rows:
        md_lines.append(
            f"| {r['series']} | {r['z_original']:+.3f} | {r['p_original']:.4f} | "
            f"{r['z_hamed_rao']:+.3f} | {r['p_hamed_rao']:.4f} | {r['p_conservative']:.4f} | "
            f"{r['holm_adj_p']} | {r['sig_after_holm']} |"
        )
    with open(TABLES_DIR / "PUBLICATION_TABLES.md", "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines) + "\n")


def main() -> None:
    cfg = load_config("config.yaml")
    s2 = load_seasonal_records()
    met = load_meteorology()
    with open(OSM_JSON, "r", encoding="utf-8") as f:
        osm_meta = json.load(f)["metadata"]
    mapped_basin_m2 = float(osm_meta["osm_mapped_basin_area_m2"])

    cross_val = json.loads(CROSS_JSON.read_text(encoding="utf-8")) if CROSS_JSON.is_file() else {}
    ml_val = json.loads(ML_JSON.read_text(encoding="utf-8")) if ML_JSON.is_file() else {}

    post_years = sorted(s2["post_monsoon"].keys())
    pre_years = sorted(s2["pre_monsoon"].keys())

    post_awei = [s2["post_monsoon"][y]["buf10_awei_m2"] for y in post_years]
    pre_awei = [s2["pre_monsoon"][y]["buf10_awei_m2"] for y in pre_years]
    post_south = [s2["post_monsoon"][y]["south_awei_m2"] for y in post_years]
    post_north = [s2["post_monsoon"][y]["north_awei_m2"] for y in post_years]
    rip_ndbi = [s2["post_monsoon"][y]["riparian_mean_ndbi"] for y in post_years]
    rip_ndvi = [s2["post_monsoon"][y]["riparian_mean_ndvi"] for y in post_years]

    # 1. Trend Tests (Original, Hamed-Rao, Seasonal MK)
    mk_post = compute_modified_mann_kendall_hamed_rao(post_awei, alpha=cfg.statistics.alpha)
    mk_pre = compute_modified_mann_kendall_hamed_rao(pre_awei, alpha=cfg.statistics.alpha)
    mk_south = compute_modified_mann_kendall_hamed_rao(post_south, alpha=cfg.statistics.alpha)
    mk_north = compute_modified_mann_kendall_hamed_rao(post_north, alpha=cfg.statistics.alpha)
    mk_ndbi = compute_modified_mann_kendall_hamed_rao(rip_ndbi, alpha=cfg.statistics.alpha)
    mk_ndvi = compute_modified_mann_kendall_hamed_rao(rip_ndvi, alpha=cfg.statistics.alpha)

    seasonal_mk = compute_seasonal_mann_kendall(
        {"pre_monsoon": pre_awei, "post_monsoon": post_awei},
        years=post_years,
        alpha=cfg.statistics.alpha,
    )

    # Holm-Bonferroni correction across primary hypothesis family (Module G10)
    holm = apply_holm_bonferroni({
        "Post-Monsoon AWEI_sh (buf10, primary)": mk_post["p_value_conservative"],
        "Pre-Monsoon AWEI_sh (buf10)": mk_pre["p_value_conservative"],
        "South Compartment Post-Monsoon": mk_south["p_value_conservative"],
        "North Compartment Post-Monsoon": mk_north["p_value_conservative"],
        "Riparian 250m Mean NDBI": mk_ndbi["p_value_conservative"],
        "Riparian 250m Mean NDVI": mk_ndvi["p_value_conservative"],
    }, alpha=cfg.statistics.alpha)

    # 2. Sen's Slope with 95% CI & non-misleading annual_change_pct (Module G5, G13, K3)
    ss_post = compute_sens_slope(post_awei, time_intervals=post_years, baseline_area=post_awei[0], alpha=cfg.statistics.alpha)
    ss_pre = compute_sens_slope(pre_awei, time_intervals=pre_years, baseline_area=pre_awei[0], alpha=cfg.statistics.alpha)

    # 3. Pettitt Change-Point Tests
    pettitt_post = compute_pettitt_test(post_awei, years=post_years, alpha=cfg.statistics.alpha)
    pettitt_pre = compute_pettitt_test(pre_awei, years=pre_years, alpha=cfg.statistics.alpha)

    # 4. Sensitivity Analyses (Module G11-G12): alternative thresholds, indices & spatial masks
    sensitivity = {}
    for label, key in [
        ("AWEI_sh > -0.10 (buf10)", "awei_thresh_m010"),
        ("AWEI_sh > -0.05 (buf10)", "awei_thresh_m005"),
        ("AWEI_sh > 0.00 (buf10, primary)", "buf10_awei_m2"),
        ("AWEI_sh > +0.05 (buf10)", "awei_thresh_p005"),
        ("AWEI_sh > +0.10 (buf10)", "awei_thresh_p010"),
        ("AWEI_sh > 0.00 (basin only, no buffer)", "basin_awei_m2"),
        ("MNDWI > 0.00 (buf10)", "buf10_mndwi_m2"),
        ("NDWI > 0.00 (buf10)", "buf10_ndwi_m2"),
    ]:
        ser = [s2["post_monsoon"][y][key] for y in post_years]
        mk_s = compute_modified_mann_kendall_hamed_rao(ser, alpha=cfg.statistics.alpha)
        ss_s = compute_sens_slope(ser, time_intervals=post_years, baseline_area=ser[0])
        pt_s = compute_pettitt_test(ser, years=post_years)
        sensitivity[label] = {
            "mean_m2": round(float(np.mean(ser)), 1),
            "mk_z_orig": round(mk_s["z_score"], 4),
            "mk_p_orig": round(mk_s["p_value"], 5),
            "sens_slope_m2_yr": round(ss_s["sens_slope"], 1),
            "pettitt_year": pt_s["change_point_year"],
            "pettitt_p": round(pt_s["p_value"], 4),
        }

    # 5. Climate Coupling & Antecedent Precipitation Windows + OLS Diagnostics (Module H)
    rain_jjas = [met[y]["jjas_mm"] for y in post_years]
    rain_jas = [met[y]["jas_mm"] for y in post_years]
    rain_on = [met[y]["on_mm"] for y in post_years]
    rain_hydro = [met[y]["hydro_mm"] for y in post_years]
    temp_jjas = [met[y]["jjas_temp_c"] for y in post_years]
    rh_post = [met[y]["post_rh_pct"] for y in post_years]

    antecedent_corr = {
        "JJAS_Jun_Sep": correlate_water_with_rainfall(post_awei, rain_jjas, years=post_years),
        "JAS_Jul_Sep": correlate_water_with_rainfall(post_awei, rain_jas, years=post_years),
        "ON_Oct_Nov": correlate_water_with_rainfall(post_awei, rain_on, years=post_years),
        "HydroYear_Dec_Nov": correlate_water_with_rainfall(post_awei, rain_hydro, years=post_years),
    }
    multi_climate = compute_multivariate_climate_analysis(
        post_awei,
        {
            "jjas_rainfall_mm": rain_jjas,
            "on_post_trans_mm": rain_on,
            "jjas_mean_temp_c": temp_jjas,
            "post_monsoon_rh_pct": rh_post,
        },
        alpha=cfg.statistics.alpha,
    )

    limitations = build_limitations_register()
    with open(LIM_JSON, "w", encoding="utf-8") as f:
        json.dump({"generated_at_utc": datetime.now(timezone.utc).isoformat(), "limitations": limitations}, f, indent=2)

    analysis_payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "site": {
            "name": cfg.site.name,
            "district": cfg.site.district,
            "state": cfg.site.state,
            "lat": cfg.site.latitude,
            "lon": cfg.site.longitude,
            "utm_crs": cfg.ground_truth.target_crs,
            "osm_mapped_basin_area_m2": mapped_basin_m2,
        },
        "post_monsoon_series": {str(y): s2["post_monsoon"][y] for y in post_years},
        "pre_monsoon_series": {str(y): s2["pre_monsoon"][y] for y in pre_years},
        "meteorology_series": {str(y): met[y] for y in post_years},
        "mann_kendall_post_monsoon": mk_post,
        "mann_kendall_pre_monsoon": mk_pre,
        "seasonal_mann_kendall": seasonal_mk,
        "compartment_trends": {"south": mk_south, "north": mk_north},
        "riparian_lulc_trends": {"ndbi": mk_ndbi, "ndvi": mk_ndvi},
        "holm_bonferroni_primary_tests": holm,
        "sens_slope_post_monsoon": ss_post,
        "sens_slope_pre_monsoon": ss_pre,
        "pettitt_change_point_post": pettitt_post,
        "pettitt_change_point_pre": pettitt_pre,
        "threshold_and_mask_sensitivity": sensitivity,
        "antecedent_rainfall_correlations": antecedent_corr,
        "multivariate_climate_analysis": multi_climate,
        "cross_sensor_validation": cross_val,
        "independent_validation_summary": ml_val,
        "limitations_register": limitations,
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(analysis_payload, f, indent=2)

    write_publication_tables(post_years, s2, met, analysis_payload)

    print("=" * 78)
    print("  JALDRISHTI — VERIFIED STATISTICAL & SENSITIVITY SUMMARY")
    print("=" * 78)
    print(f"  Post-Monsoon AWEI_sh: Z={mk_post['z_score']:+.3f} (p={mk_post['p_value']:.4f}), Sen={ss_post['sens_slope']:+,.1f} m²/yr [95% CI: {ss_post['ci_95_lower']:+,.0f} to {ss_post['ci_95_upper']:+,.0f}]")
    print(f"  Seasonal MK (Pre+Post): Z={seasonal_mk['z_score']:+.3f} (p={seasonal_mk['p_value']:.4f}), Seasonal Sen={seasonal_mk['seasonal_sens_slope']:+,.1f} m²/yr")
    print(f"  Pettitt Shift (Post): Year={pettitt_post['change_point_year']} (K={pettitt_post['k_statistic']:.0f}, p={pettitt_post['p_value']:.4f})")
    print(f"  Riparian NDVI Check : p_orig={mk_ndvi['p_value']:.4f}, p_HR={mk_ndvi['p_value_modified']:.5f} (deflation_warn={mk_ndvi['small_sample_variance_deflation_warning']}), Holm p={holm['Riparian 250m Mean NDVI']['holm_adjusted_p_value']:.4f}")
    print(f"  Antecedent Rain (ON): r={antecedent_corr['ON_Oct_Nov']['pearson_r']:+.3f} (p={antecedent_corr['ON_Oct_Nov']['pearson_p_value']:.4f})")
    print(f"  ✓ Saved JSON & Tables -> {OUT_JSON}, {TABLES_DIR}/")
    print("=" * 78)


if __name__ == "__main__":
    main()

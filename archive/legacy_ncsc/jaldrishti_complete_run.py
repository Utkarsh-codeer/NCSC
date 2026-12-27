#!/usr/bin/env python3
"""
=============================================================================
JalDrishti (जलदृष्टि) — Complete Submission Package Compiler
=============================================================================
Reads verified outputs from:
  - outputs/reports/REAL_DATA_ANALYSIS.json
  - outputs/reports/ML_EVALUATION.json
  - data/raw/moti_jheel_real_areas.csv
  - data/raw/kanpur_real_monsoon_rainfall.csv
  - data/ground_truth/moti_jheel_perimeter.gpx

Generates dynamic figures, multi-page scientific PDF, and JSON exports into
FINAL_SUBMISSION_PACKAGE/ with zero hardcoded metrics or template survey claims.
=============================================================================
"""

import json
import shutil
import warnings
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.gridspec as gridspec
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np
from scipy.stats import norm

warnings.filterwarnings("ignore")

OUT = Path("FINAL_SUBMISSION_PACKAGE")
(OUT / "figures").mkdir(parents=True, exist_ok=True)
(OUT / "data").mkdir(parents=True, exist_ok=True)
(OUT / "civic_dossiers").mkdir(parents=True, exist_ok=True)

TIMESTAMP = datetime.now().strftime("%Y-%m-%d %H:%M IST")

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.titlesize": 12.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 10.5,
    "figure.facecolor": "#fafafa",
    "axes.facecolor": "#f8f9fa",
    "grid.color": "#d5d8dc",
    "grid.linewidth": 0.7,
})

BLUE = "#1565c0"
RED = "#c62828"
GREEN = "#2e7d32"
ORANGE = "#ef6c00"
PURPLE = "#6a1b9a"
TEAL = "#00838f"


def load_verified_outputs():
    with open("outputs/reports/REAL_DATA_ANALYSIS.json", "r", encoding="utf-8") as f:
        analysis = json.load(f)
    ml_path = Path("outputs/reports/ML_EVALUATION.json")
    ml_eval = {}
    if ml_path.is_file():
        with open(ml_path, "r", encoding="utf-8") as f:
            ml_eval = json.load(f)
    return analysis, ml_eval


def chart_history(analysis):
    post = analysis["post_monsoon_series"]
    pre = analysis["pre_monsoon_series"]
    years = sorted(int(y) for y in post.keys())
    post_ha = np.array([post[str(y)]["awei_buf10_m2"] / 10000.0 for y in years])
    pre_ha = np.array([pre.get(str(y), {}).get("awei_buf10_m2", np.nan) / 10000.0 for y in years])
    basin_ha = analysis["site"]["osm_mapped_basin_m2"] / 10000.0

    fig, ax = plt.subplots(figsize=(11.5, 5.8), dpi=200)
    ax.fill_between(years, post_ha, alpha=0.14, color=BLUE)
    ax.plot(years, post_ha, "o-", color=BLUE, lw=2.6, ms=7.5, label="Post-Monsoon (OND) AWEI_sh")
    ax.plot(years, pre_ha, "^--", color=ORANGE, lw=2.0, ms=6.5, label="Pre-Monsoon (MAM) AWEI_sh")
    ax.axhline(basin_ha, ls=":", color=PURPLE, lw=1.8, label=f"OSM Twin-Basin Capacity ({basin_ha:.2f} ha)")
    for y, a in zip(years, post_ha):
        ax.text(y, a + 0.08, f"{a:.2f}", ha="center", va="bottom", fontsize=7.5, color="#222")

    ax.set_title("Moti Jheel — Polygon-Clipped Seasonal Surface Water Extent (2016–2026)\n"
                 "Sentinel-2 L2A (SCL Cloud-Masked, PB >= 04.00 Harmonized, AWEI_sh > 0.0)")
    ax.set_xlabel("Year")
    ax.set_ylabel("Water Surface Area (Hectares)")
    ax.set_ylim(0, max(6.8, basin_ha + 1.0))
    ax.set_xticks(years)
    ax.legend(loc="lower right")
    ax.grid(True, alpha=0.5)
    fig.tight_layout()
    return fig


def chart_rainfall_decoupling(analysis):
    post = analysis["post_monsoon_series"]
    years = sorted(int(y) for y in post.keys())
    post_ha = [post[str(y)]["awei_buf10_m2"] / 10000.0 for y in years]
    rain = [post[str(y)]["jjas_rainfall_mm"] for y in years]
    rc = analysis["rainfall_correlation"]
    multi = analysis.get("multivariate_climate_analysis", {}).get("multiple_ols_regression", {})

    fig, ax1 = plt.subplots(figsize=(11.5, 5.8), dpi=200)
    ax1.plot(years, post_ha, "o-", color=BLUE, lw=2.6, ms=7.5, label="Post-Monsoon Water Area (ha)")
    ax1.set_xlabel("Year")
    ax1.set_ylabel("Water Surface Area (Hectares)", color=BLUE, fontweight="bold")
    ax1.tick_params(axis="y", labelcolor=BLUE)
    ax1.set_ylim(0, 6.8)
    ax1.set_xticks(years)

    ax2 = ax1.twinx()
    ax2.bar(years, rain, color=GREEN, alpha=0.30, width=0.45, label="NASA POWER JJAS Rainfall (mm)")
    ax2.set_ylabel("JJAS Rainfall (mm)", color=GREEN, fontweight="bold")
    ax2.tick_params(axis="y", labelcolor=GREEN)
    ax2.set_ylim(400, 1450)

    fig.suptitle(
        "Meteorological Coupling Analysis (Sentinel-2 Water Area vs. NASA POWER JJAS Rain)\n"
        f"Pearson r = {rc['pearson_r']:+.4f} (p = {rc['pearson_p_value']:.4f}, R² = {rc['r_squared']:.4f}) | "
        f"Multi-Climate OLS R² = {multi.get('r_squared', 0.0):.3f} (F p = {multi.get('f_p_value', 1.0):.3f})",
        fontsize=11.5, fontweight="bold",
    )
    l1, lb1 = ax1.get_legend_handles_labels()
    l2, lb2 = ax2.get_legend_handles_labels()
    ax1.legend(l1 + l2, lb1 + lb2, loc="upper left")
    fig.tight_layout()
    return fig


def chart_compartments(analysis):
    post = analysis["post_monsoon_series"]
    years = sorted(int(y) for y in post.keys())
    south = [post[str(y)]["south_awei_m2"] / 10000.0 for y in years]
    north = [post[str(y)]["north_awei_m2"] / 10000.0 for y in years]

    fig, ax = plt.subplots(figsize=(11.5, 5.5), dpi=200)
    x = np.arange(len(years))
    w = 0.36
    ax.bar(x - w / 2, south, width=w, color=RED, alpha=0.85, label="South Compartment (way 33099232, 2.65 ha)")
    ax.bar(x + w / 2, north, width=w, color=BLUE, alpha=0.85, label="North Compartment (way 33099233, 2.79 ha)")
    ax.set_xticks(x)
    ax.set_xticklabels(years)
    ax.set_xlabel("Year (Post-Monsoon Composite)")
    ax.set_ylabel("Open Water Area (Hectares)")
    ax.set_ylim(0, 3.3)
    ax.set_title("Twin-Compartment Hydrological Dynamics: South vs. North Reservoir (2016–2026)")
    ax.legend(loc="upper left")
    ax.grid(True, axis="y", alpha=0.5)
    fig.tight_layout()
    return fig


def chart_pettitt_and_sens(analysis):
    post = analysis["post_monsoon_series"]
    years = np.array(sorted(int(y) for y in post.keys()), dtype=float)
    areas_ha = np.array([post[str(int(y))]["awei_buf10_m2"] / 10000.0 for y in years])
    cp = analysis["pettitt_change_point_post"]
    ss = analysis["sens_slope_post_monsoon"]
    slope_ha = ss["sens_slope"] / 10000.0
    sen_line = slope_ha * years + (np.median(areas_ha) - slope_ha * np.median(years))

    fig, ax = plt.subplots(figsize=(11.5, 5.5), dpi=200)
    ax.plot(years, areas_ha, "o-", color=BLUE, lw=2.4, ms=7, label="Observed Post-Monsoon AWEI_sh")
    ax.plot(years, sen_line, "--", color=ORANGE, lw=2.2,
            label=f"Sen's Slope: {ss['sens_slope']:+,.0f} m²/yr ({ss['annual_loss_pct']:+.2f}%/yr)")
    cp_yr = cp["change_point_year"]
    ax.axvline(cp_yr - 0.5, color=RED, ls="--", lw=2.0,
               label=f"Pettitt Shift @ {cp_yr} (K={cp['k_statistic']:.0f}, p={cp['p_value']:.4f})")
    ax.hlines(cp["pre_regime_mean"] / 10000.0, years[0], cp_yr - 1, colors=RED, ls=":", lw=2.0,
              label=f"Pre-Shift Mean: {cp['pre_regime_mean']/10000:.2f} ha")
    ax.hlines(cp["post_regime_mean"] / 10000.0, cp_yr, years[-1], colors=GREEN, ls=":", lw=2.0,
              label=f"Post-Shift Mean: {cp['post_regime_mean']/10000:.2f} ha")
    ax.set_title("Pettitt Non-Parametric Regime Shift & Sen's Slope Analysis (2016–2026)")
    ax.set_xlabel("Year")
    ax.set_ylabel("Water Surface Area (Hectares)")
    ax.set_ylim(0, 6.8)
    ax.set_xticks(years.astype(int))
    ax.legend(loc="upper left", fontsize=8.5)
    ax.grid(True, alpha=0.5)
    fig.tight_layout()
    return fig


def chart_future_bounded(analysis):
    post = analysis["post_monsoon_series"]
    years = sorted(int(y) for y in post.keys())
    areas_ha = [post[str(y)]["awei_buf10_m2"] / 10000.0 for y in years]
    fp = analysis["future_projections"]
    basin_ha = analysis["site"]["osm_mapped_basin_m2"] / 10000.0
    fut_yrs = sorted(int(y) for y in fp["projections_basin_bounded_m2"].keys())
    bounded = [fp["projections_basin_bounded_m2"][str(y)] / 10000.0 for y in fut_yrs]
    ci_lo = [min(basin_ha, fp["prediction_intervals_95_m2"][str(y)][0] / 10000.0) for y in fut_yrs]
    ci_hi = [fp["prediction_intervals_95_m2"][str(y)][1] / 10000.0 for y in fut_yrs]

    fig, ax = plt.subplots(figsize=(11.5, 5.5), dpi=200)
    ax.plot(years, areas_ha, "o-", color=BLUE, lw=2.5, ms=7, label="Observed Post-Monsoon Area (2016–2026)")
    ax.plot(fut_yrs, bounded, "s:", color=TEAL, lw=2.2, label="Basin-Bounded Trend Projection (2027–2035)")
    ax.fill_between(fut_yrs, ci_lo, ci_hi, color=TEAL, alpha=0.14, label="Unbounded OLS 95% Prediction Interval")
    ax.axhline(basin_ha, color=PURPLE, ls=":", lw=1.8, label=f"Mapped Basin Ceiling ({basin_ha:.2f} ha)")
    ax.axhline(basin_ha * 0.25, color=RED, ls=":", lw=1.5, label=f"25% Critical Threshold ({basin_ha*0.25:.2f} ha)")
    ax.set_title("Basin-Bounded Linear Trajectory & Uncertainty Bounds (2016–2035)")
    ax.set_xlabel("Year")
    ax.set_ylabel("Water Surface Area (Hectares)")
    ax.set_ylim(0, 8.5)
    ax.legend(loc="upper left", fontsize=8.5)
    ax.grid(True, alpha=0.5)
    fig.tight_layout()
    return fig


def chart_ml_and_cross_sensor(analysis, ml_eval):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.4), dpi=200)

    # Left: ML benchmark F1 & IoU
    bench = ml_eval.get("random_forest_evaluation", {}).get("benchmark_table", [])
    yolo_agg = ml_eval.get("yolo_evaluation", {}).get("moti_jheel_real_rgb_evaluation", {}).get("aggregate_metrics_vs_awei", {})
    names, f1s, ious = [], [], []
    for row in bench:
        names.append(row["Method / Model"].replace("Multi-Spectral ", "RF ").replace(" (> 0.0)", ""))
        f1s.append(row["F1-Score"])
        ious.append(row["IoU (Water Class)"])
    if yolo_agg:
        names.append("YOLOv8s-Seg\n(Moti Jheel RGB)")
        f1s.append(yolo_agg["F1-Score"])
        ious.append(yolo_agg["IoU (Water Class)"])

    x = np.arange(len(names))
    ax1.bar(x - 0.18, f1s, width=0.35, color=BLUE, label="F1-Score")
    ax1.bar(x + 0.18, ious, width=0.35, color=ORANGE, label="IoU (Water Class)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(names, rotation=12, ha="right", fontsize=8.5)
    ax1.set_ylim(0, 1.1)
    ax1.set_title("Water Classification Benchmark (Held-Out 2022–2026)")
    ax1.set_ylabel("Score [0–1]")
    ax1.legend()
    ax1.grid(True, axis="y", alpha=0.4)

    # Right: Landsat vs Sentinel-2 cross-sensor validation
    ls = analysis.get("cross_sensor_validation", {}).get("landsat_cross_sensor", [])
    if ls:
        ls_yrs = [r["year"] for r in ls]
        ls_m2 = [r["landsat_mndwi_m2"] / 10000.0 for r in ls]
        s2_m2 = [r["sentinel2_mndwi_m2"] / 10000.0 for r in ls]
        xl = np.arange(len(ls_yrs))
        ax2.bar(xl - 0.18, s2_m2, width=0.35, color=BLUE, label="Sentinel-2 MNDWI (10m)")
        ax2.bar(xl + 0.18, ls_m2, width=0.35, color=GREEN, label="Landsat 8/9 MNDWI (30m)")
        ax2.set_xticks(xl)
        ax2.set_xticklabels(ls_yrs)
        ax2.set_ylabel("Water Surface Area (ha)")
        ax2.set_title("Cross-Sensor Verification: Sentinel-2 vs. Landsat C2 L2")
        ax2.legend()
        ax2.grid(True, axis="y", alpha=0.4)
    else:
        ax2.text(0.5, 0.5, "No Landsat cross-sensor records", ha="center", va="center")

    fig.tight_layout()
    return fig


def chart_mannkendall(analysis):
    post = analysis["post_monsoon_series"]
    years = sorted(int(y) for y in post.keys())
    areas = [post[str(y)]["awei_buf10_m2"] for y in years]
    mk = analysis["mann_kendall_post_monsoon"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.4), dpi=200)
    n = len(years)
    mat = np.zeros((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            d = areas[j] - areas[i]
            mat[i, j] = 1 if d > 0 else (-1 if d < 0 else 0)
    im = ax1.imshow(mat, cmap="RdYlGn", vmin=-1, vmax=1, aspect="auto")
    ax1.set_xticks(range(n)); ax1.set_xticklabels(years, rotation=45, ha="right", fontsize=8)
    ax1.set_yticks(range(n)); ax1.set_yticklabels(years, fontsize=8)
    ax1.set_title(f"Mann-Kendall Concordance (S={mk['s_statistic']}, tau={mk['tau']:+.3f})")
    plt.colorbar(im, ax=ax1, fraction=0.046, pad=0.04)

    x_g = np.linspace(-5, 5, 400)
    y_g = norm.pdf(x_g)
    ax2.plot(x_g, y_g, color=BLUE, lw=2.2, label="N(0, 1)")
    ax2.fill_between(x_g, y_g, where=(np.abs(x_g) > 1.96), color=RED, alpha=0.3, label="Rejection Zone (alpha=0.05)")
    ax2.axvline(mk["z_score"], color=ORANGE, ls="--", lw=2.0, label=f"Original Z = {mk['z_score']:+.3f} (p={mk['p_value']:.4f})")
    ax2.axvline(mk["z_score_modified"], color=GREEN, ls="-.", lw=2.2, label=f"Hamed-Rao Z* = {mk['z_score_modified']:+.3f} (p*={mk['p_value_modified']:.4f})")
    ax2.set_title("Mann-Kendall & Hamed-Rao Significance")
    ax2.set_xlabel("Z Statistic")
    ax2.legend(fontsize=8)
    ax2.grid(True, alpha=0.4)
    fig.tight_layout()
    return fig


def chart_stats_dashboard(analysis, ml_eval):
    mk = analysis["mann_kendall_post_monsoon"]
    smk = analysis["seasonal_mann_kendall"]
    ss = analysis["sens_slope_post_monsoon"]
    cp = analysis["pettitt_change_point_post"]
    rc = analysis["rainfall_correlation"]
    post = analysis["post_monsoon_series"]
    years = sorted(int(y) for y in post.keys())
    a_start = post[str(years[0])]["awei_buf10_m2"]
    a_end = post[str(years[-1])]["awei_buf10_m2"]
    pct_net = (a_end - a_start) / a_start * 100.0
    yolo_agg = ml_eval.get("yolo_evaluation", {}).get("moti_jheel_real_rgb_evaluation", {}).get("aggregate_metrics_vs_awei", {})
    rf_metrics = ml_eval.get("random_forest_evaluation", {}).get("rf_metrics", {})

    fig = plt.figure(figsize=(13.5, 7.5), dpi=200, facecolor="#0d1b2a")
    gs = gridspec.GridSpec(2, 4, figure=fig, hspace=0.45, wspace=0.3)

    def box(ax, title, val, sub, col):
        ax.set_facecolor("#1a2b3c")
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_edgecolor(col); sp.set_linewidth(2.2)
        ax.text(0.5, 0.70, val, ha="center", va="center", transform=ax.transAxes, fontsize=17, fontweight="bold", color=col)
        ax.text(0.5, 0.42, title, ha="center", va="center", transform=ax.transAxes, fontsize=9.5, fontweight="bold", color="#eee")
        ax.text(0.5, 0.18, sub, ha="center", va="center", transform=ax.transAxes, fontsize=8, color="#b0bec5")

    box(fig.add_subplot(gs[0, 0]), "Hamed-Rao Mod MK", f"Z* = {mk['z_score_modified']:+.2f}", f"p* = {mk['p_value_modified']:.4f} | lag1={mk['lag1_rank_autocorr']}", GREEN)
    box(fig.add_subplot(gs[0, 1]), "Seasonal MK (Pre+Post)", f"Z = {smk['z_score']:+.2f}", f"p = {smk['p_value']:.4f} | Sen={smk['seasonal_sens_slope']:+,.0f} m²/yr", GREEN)
    box(fig.add_subplot(gs[0, 2]), "Pettitt Shift Year", f"{cp['change_point_year']}", f"p = {cp['p_value']:.4f} | {cp['pre_regime_mean']/1e4:.2f}→{cp['post_regime_mean']/1e4:.2f} ha", ORANGE)
    box(fig.add_subplot(gs[0, 3]), "Net Post-Monsoon", f"{pct_net:+.1f}%", f"{a_start:,.0f} → {a_end:,.0f} m² ({years[0]}–{years[-1]})", ORANGE)

    box(fig.add_subplot(gs[1, 0]), "Sen's Slope (Post)", f"{ss['sens_slope']:+,.0f} m²/yr", f"{ss['annual_loss_pct']:+.2f}%/yr median gradient", TEAL)
    box(fig.add_subplot(gs[1, 1]), "JJAS Rain Coupling", f"r = {rc['pearson_r']:+.3f}", f"p = {rc['pearson_p_value']:.3f} | R² = {rc['r_squared']:.3f}", TEAL)
    box(fig.add_subplot(gs[1, 2]), "RF Holdout IoU", f"{rf_metrics.get('iou', 0.0):.3f}", f"Kappa={rf_metrics.get('cohen_kappa', 0.0):.3f} (2022–2026)", BLUE)
    box(fig.add_subplot(gs[1, 3]), "YOLOv8s-Seg RGB IoU", f"{yolo_agg.get('IoU (Water Class)', 0.0):.3f}", f"F1={yolo_agg.get('F1-Score', 0.0):.3f} on Moti Jheel RGB", RED)

    fig.text(0.5, 0.95, "JALDRISHTI — VERIFIED PRODUCTION STATISTICS & MODEL DASHBOARD", ha="center", fontsize=14, fontweight="bold", color="white")
    fig.text(0.5, 0.02, f"Moti Jheel, Kanpur | Sentinel-2 L2A (AWEI_sh) + NASA POWER + OSM Twin Basins | {TIMESTAMP}", ha="center", fontsize=8, color="#90a4ae")
    return fig


def main():
    analysis, ml_eval = load_verified_outputs()
    figs_dir = OUT / "figures"
    for old_png in figs_dir.glob("*.png"):
        old_png.unlink()

    figs = [
        ("01_historical_water_area_trend.png", chart_history(analysis)),
        ("02_rainfall_decoupling_proof.png", chart_rainfall_decoupling(analysis)),
        ("03_compartment_dynamics.png", chart_compartments(analysis)),
        ("04_pettitt_and_sens_slope.png", chart_pettitt_and_sens(analysis)),
        ("05_future_projections_bounded.png", chart_future_bounded(analysis)),
        ("06_ml_and_cross_sensor_benchmark.png", chart_ml_and_cross_sensor(analysis, ml_eval)),
        ("07_mann_kendall_analysis.png", chart_mannkendall(analysis)),
        ("08_statistics_dashboard.png", chart_stats_dashboard(analysis, ml_eval)),
    ]

    pdf_path = OUT / "JALDRISHTI_COMPLETE_SCIENTIFIC_REPORT.pdf"
    with PdfPages(str(pdf_path)) as pdf:
        for fname, fig in figs:
            p = figs_dir / fname
            fig.savefig(p, dpi=200, bbox_inches="tight", facecolor=fig.get_facecolor())
            pdf.savefig(fig, bbox_inches="tight", facecolor=fig.get_facecolor())
            plt.close(fig)
            print(f"  ✓ Saved {p}")

    # Copy verified data & dossiers
    shutil.copy2("data/raw/moti_jheel_real_areas.csv", OUT / "data" / "moti_jheel_real_areas.csv")
    shutil.copy2("data/raw/moti_jheel_real_areas.json", OUT / "data" / "moti_jheel_real_areas.json")
    shutil.copy2("data/raw/kanpur_real_monsoon_rainfall.csv", OUT / "data" / "kanpur_real_monsoon_rainfall.csv")
    shutil.copy2("data/raw/kanpur_real_monsoon_rainfall.json", OUT / "data" / "kanpur_real_monsoon_rainfall.json")
    shutil.copy2("data/ground_truth/moti_jheel_perimeter.gpx", OUT / "data" / "moti_jheel_perimeter.gpx")
    shutil.copy2("outputs/reports/REAL_DATA_ANALYSIS.json", OUT / "data" / "FULL_STATISTICAL_RESULTS.json")
    shutil.copy2("outputs/reports/REAL_DATA_ANALYSIS.json", OUT / "civic_dossiers" / "REAL_DATA_ANALYSIS.json")
    shutil.copy2("outputs/reports/MOTI_JHEEL_CIVIC_ACTION_DOSSIER.md", OUT / "civic_dossiers" / "MOTI_JHEEL_CIVIC_ACTION_DOSSIER.md")
    shutil.copy2("outputs/reports/MOTI_JHEEL_PREVENTION_AND_PRECAUTION_GUIDE.md", OUT / "civic_dossiers" / "MOTI_JHEEL_PREVENTION_AND_PRECAUTION_GUIDE.md")
    shutil.copy2("JALDRISHTI_AUDIT_AND_DOCUMENTATION.md", OUT / "JALDRISHTI_AUDIT_AND_DOCUMENTATION.md")
    shutil.copy2("docs/TECHNICAL_DOCUMENTATION.md", OUT / "TECHNICAL_DOCUMENTATION.md")
    shutil.copy2("docs/MODEL_CARD.md", OUT / "MODEL_CARD.md")
    shutil.copy2("README.md", OUT / "README.md")
    print(f"  ✓ Compiled {pdf_path}")


if __name__ == "__main__":
    main()

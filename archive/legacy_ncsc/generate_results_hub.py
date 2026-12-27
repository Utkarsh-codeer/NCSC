#!/usr/bin/env python3
"""
=============================================================================
JalDrishti — RESULTS Hub Compiler (100% Data-Driven)
=============================================================================
Compiles RESULTS/ PDFs, Charts, Markdown Reports, and Verified Data strictly
from outputs/reports/REAL_DATA_ANALYSIS.json and outputs/reports/ML_EVALUATION.json.
Zero hardcoded statistics, survey claims, or stale narratives.
=============================================================================
"""

import json
import shutil
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from pypdf import PdfWriter

from jaldrishti_complete_run import (
    chart_compartments,
    chart_future_bounded,
    chart_history,
    chart_mannkendall,
    chart_ml_and_cross_sensor,
    chart_pettitt_and_sens,
    chart_rainfall_decoupling,
    chart_stats_dashboard,
    load_verified_outputs,
)
import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).parent
RESULTS_DIR = PROJECT_ROOT / "RESULTS"
PDFS_DIR = RESULTS_DIR / "PDFs"
CHARTS_DIR = RESULTS_DIR / "CHARTS"
DOCS_DIR = RESULTS_DIR / "DOCUMENTS"
DATA_DIR = RESULTS_DIR / "DATA"

for d in (RESULTS_DIR, PDFS_DIR, CHARTS_DIR, DOCS_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

TIMESTAMP = datetime.now().strftime("%Y-%m-%d %H:%M IST")
NAVY = "#0f2b48"


def _build_pdf(path: Path, story: list) -> None:
    doc = SimpleDocTemplate(str(path), pagesize=letter, leftMargin=54, rightMargin=54, topMargin=48, bottomMargin=48)
    doc.build(story)
    print(f"  ✓ PDF: {path.name}")


def main() -> None:
    analysis, ml_eval = load_verified_outputs()

    # Clear stale outputs before regenerating
    for folder in (CHARTS_DIR, DOCS_DIR, PDFS_DIR, DATA_DIR):
        for old_file in folder.glob("*"):
            if old_file.is_file():
                old_file.unlink()

    # 1. Generate high-res PNG + PDF charts
    chart_specs = [
        ("01_historical_water_area_trend", chart_history(analysis)),
        ("02_rainfall_decoupling_proof", chart_rainfall_decoupling(analysis)),
        ("03_compartment_dynamics", chart_compartments(analysis)),
        ("04_pettitt_and_sens_slope", chart_pettitt_and_sens(analysis)),
        ("05_future_projections_bounded", chart_future_bounded(analysis)),
        ("06_ml_and_cross_sensor_benchmark", chart_ml_and_cross_sensor(analysis, ml_eval)),
        ("07_mann_kendall_significance_heatmap", chart_mannkendall(analysis)),
        ("08_master_statistics_dashboard", chart_stats_dashboard(analysis, ml_eval)),
    ]
    for stem, fig in chart_specs:
        fig.savefig(CHARTS_DIR / f"{stem}.png", dpi=300, bbox_inches="tight", facecolor=fig.get_facecolor())
        fig.savefig(CHARTS_DIR / f"{stem}.pdf", bbox_inches="tight", facecolor=fig.get_facecolor())
        plt.close(fig)

    # 2. Build dynamic Markdown documents
    post = analysis["post_monsoon_series"]
    years = sorted(int(y) for y in post.keys())
    mk = analysis["mann_kendall_post_monsoon"]
    smk = analysis["seasonal_mann_kendall"]
    ss = analysis["sens_slope_post_monsoon"]
    cp = analysis["pettitt_change_point_post"]
    rc = analysis["rainfall_correlation"]
    multi = analysis["multivariate_climate_analysis"]["multiple_ols_regression"]

    md_summary = [
        "# JalDrishti — Verified Empirical Summary",
        f"**Site**: {analysis['site']['name']} ({analysis['site']['lat']}°N, {analysis['site']['lon']}°E) | **Generated**: {TIMESTAMP}",
        f"**OSM Mapped Basin Capacity**: {analysis['site']['osm_mapped_basin_m2']:,.1f} m² (ways 33099232 & 33099233)\n",
        "| Year | Post-Monsoon AWEI_sh (m²) | Post-Monsoon MNDWI (m²) | South Basin (m²) | North Basin (m²) | JJAS Rain (mm) |",
        "| :---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for y in years:
        row = post[str(y)]
        md_summary.append(
            f"| {y} | {row['awei_buf10_m2']:,.0f} | {row['mndwi_buf10_m2']:,.0f} | "
            f"{row['south_awei_m2']:,.0f} | {row['north_awei_m2']:,.0f} | {row['jjas_rainfall_mm']:.1f} |"
        )
    md_summary.extend([
        "\n## Statistical & Model Summary",
        f"- **Original Mann-Kendall (Post-Monsoon AWEI_sh):** $Z = {mk['z_score']:+.4f}, p = {mk['p_value']:.5f}, \\tau = {mk['tau']:+.4f}$",
        f"- **Hamed-Rao Modified MK:** $Z^* = {mk['z_score_modified']:+.4f}, p^* = {mk['p_value_modified']:.5f}$ (lag-1 ACF = {mk['lag1_rank_autocorr']})",
        f"- **Seasonal Mann-Kendall (Pre + Post):** $Z = {smk['z_score']:+.4f}, p = {smk['p_value']:.5f}$, Seasonal Sen's Slope = {smk['seasonal_sens_slope']:+,.1f} m²/yr",
        f"- **Pettitt Change-Point:** {cp['change_point_year']} ($K_T = {cp['k_statistic']:.0f}, p = {cp['p_value']:.4f}$; {cp['pre_regime_mean']:,.0f} → {cp['post_regime_mean']:,.0f} m²)",
        f"- **Meteorological Coupling:** JJAS Rain $r = {rc['pearson_r']:+.4f}$ ($p = {rc['pearson_p_value']:.4f}$); Multi-Climate OLS $R^2 = {multi.get('r_squared', 0):.4f}$ ($F p = {multi.get('f_p_value', 1):.4f}$)",
    ])
    with open(DOCS_DIR / "01_VERIFIED_EMPIRICAL_SUMMARY.md", "w", encoding="utf-8") as f:
        f.write("\n".join(md_summary))

    # 3. Compile Master PDF
    styles = getSampleStyleSheet()
    title_st = ParagraphStyle("T", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=colors.HexColor(NAVY), spaceAfter=6)
    body_st = ParagraphStyle("B", parent=styles["Normal"], fontName="Helvetica", fontSize=9.5, leading=13, spaceAfter=8)

    story = [
        Paragraph("JalDrishti — Verified Remote Sensing & Statistical Results", title_st),
        Paragraph(f"Moti Jheel Twin Reservoirs, Kanpur | Generated: {TIMESTAMP}", body_st),
        HRFlowable(width="100%", thickness=1.2, color=colors.HexColor(NAVY), spaceAfter=8),
        Paragraph(
            f"<b>Key Verified Metrics (n={len(years)} years, 2016–2026):</b> "
            f"Hamed-Rao Modified MK Z*={mk['z_score_modified']:+.3f} (p*={mk['p_value_modified']:.4f}), "
            f"Seasonal MK Z={smk['z_score']:+.3f} (p={smk['p_value']:.4f}), "
            f"Pettitt Shift={cp['change_point_year']} (p={cp['p_value']:.4f}), "
            f"JJAS Rain r={rc['pearson_r']:+.3f} (p={rc['pearson_p_value']:.4f}).",
            body_st,
        ),
        Image(str(CHARTS_DIR / "01_historical_water_area_trend.png"), width=6.6 * inch, height=3.3 * inch),
        Spacer(1, 8),
        Image(str(CHARTS_DIR / "03_compartment_dynamics.png"), width=6.6 * inch, height=3.2 * inch),
        Spacer(1, 8),
        Image(str(CHARTS_DIR / "04_pettitt_and_sens_slope.png"), width=6.6 * inch, height=3.2 * inch),
        Spacer(1, 8),
        Image(str(CHARTS_DIR / "06_ml_and_cross_sensor_benchmark.png"), width=6.6 * inch, height=2.8 * inch),
        Spacer(1, 8),
        Image(str(CHARTS_DIR / "08_master_statistics_dashboard.png"), width=6.6 * inch, height=3.6 * inch),
    ]
    master_pdf = RESULTS_DIR / "JALDRISHTI_MASTER_FINAL_RESULTS.pdf"
    _build_pdf(master_pdf, story)

    # Copy verified datasets
    for src_name in [
        "data/raw/kanpur_real_monsoon_rainfall.csv",
        "data/raw/moti_jheel_real_areas.csv",
        "data/ground_truth/moti_jheel_perimeter.gpx",
        "data/ground_truth/moti_jheel_osm_boundary.geojson",
        "data/processed/cross_sensor_validation.json",
        "outputs/reports/REAL_DATA_ANALYSIS.json",
        "outputs/reports/ML_EVALUATION.json",
    ]:
        p = PROJECT_ROOT / src_name
        if p.is_file():
            shutil.copy2(p, DATA_DIR / p.name)

    print("  ✓ RESULTS/ Hub updated strictly from verified outputs.")


if __name__ == "__main__":
    main()

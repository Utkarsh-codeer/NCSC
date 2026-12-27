"""
Data-Driven Conservation, Management & Causal Synthesis Engine.
Generates reports strictly aligned with observed statistical trajectories
(avoiding hardcoded degradation defaults when recovery or regime shifts occur).
"""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional


def generate_comprehensive_restoration_guide(
    site_name: str,
    district: str,
    state: str,
    coords: str,
    stats_data: Dict[str, Any],
    rainfall_data: Dict[str, Any],
    projection_data: Dict[str, Any],
    output_path: Optional[str] = None,
    change_point_data: Optional[Dict[str, Any]] = None,
) -> str:
    """Generate a data-driven water body diagnostics and conservation blueprint."""
    now_str = datetime.now().strftime("%d %B %Y")

    slope = float(stats_data.get("sens_slope", 0.0))
    p_val = float(stats_data.get("p_value", 1.0))
    z_score = float(stats_data.get("z_score", 0.0))
    trend_dir = str(stats_data.get("trend", "no_trend")).upper()

    r_val = float(rainfall_data.get("pearson_r", 0.0))
    r_pval = float(rainfall_data.get("pearson_p_value", 1.0))
    r_sq = float(rainfall_data.get("r_squared", 0.0))

    baseline_area = float(projection_data.get("baseline_area_m2", 0.0))
    current_area = float(projection_data.get("current_area_m2", 0.0))
    pct_change = ((current_area - baseline_area) / baseline_area * 100.0) if baseline_area > 0 else 0.0

    mk_note = "Statistically significant trend (p < 0.05)." if p_val < 0.05 else "Not statistically significant (p >= 0.05)."
    rain_note = "Decoupled from same-year monsoon precipitation." if rainfall_data.get("decoupling_detected") else "Coupled with monsoon precipitation."

    md = [
        "# JalDrishti: Water Body Forensic Diagnostics & Conservation Blueprint",
        f"**Target Site**: {site_name} | **District**: {district}, {state} ({coords})",
        f"**Generated**: {now_str} | **Framework**: Open-Source Multi-Spectral & Statistical Audit",
        f"**Legal Context**: Supreme Court of India (*Hinch Lal Tiwari vs. Kamala Devi, 2001*)\n",
        "---\n",
        "## PART 1: Observed Hydrological Trajectory & Climate Coupling",
        "| Scientific Metric | Observed Value | Empirical Interpretation |",
        "| :--- | :--- | :--- |",
        f"| **Mann-Kendall Monotonic Trend** | **{trend_dir}** ($Z = {z_score:+.3f}, p = {p_val:.4f}$) | {mk_note} |",
        f"| **Sen's Slope Rate** | **{slope:+,.1f} m²/year** | Robust median annual surface area change. |",
        f"| **Net Surface Change** | **{pct_change:+.1f}%** | Baseline: {baseline_area:,.0f} m² → Latest: {current_area:,.0f} m². |",
        f"| **JJAS Rainfall Correlation ($r$)** | **$r = {r_val:+.3f}$** ($p = {r_pval:.4f}, R^2 = {r_sq:.3f}$) | {rain_note} |\n",
    ]

    if change_point_data:
        md.extend([
            "### 1.1 Pettitt Regime-Shift Detection",
            f"- **Detected Inflection Year**: **{change_point_data.get('change_point_year')}** "
            f"($K_T = {change_point_data.get('k_statistic', 0):.0f}, p = {change_point_data.get('p_value', 1.0):.4f}$)",
            f"- **Pre-Shift Mean**: {change_point_data.get('pre_regime_mean', 0):,.1f} m² → "
            f"**Post-Shift Mean**: {change_point_data.get('post_regime_mean', 0):,.1f} m² "
            f"({change_point_data.get('regime_shift_pct', 0):+.1f}%)\n",
        ])

    md.extend([
        "## PART 2: Trajectory Context & Management Implications",
        f"> {projection_data.get('projection_interpretation', '')}\n",
        "## PART 3: Evidence-Based Maintenance & Protection Protocol",
        "1. **Compartment Hydrological Balance:** Monitor both South and North compartments independently using Sentinel-2 `AWEI_sh`/`MNDWI` to detect early compartment drying (as observed in the South basin during 2019–2020).",
        "2. **Inflow & Silt Trap Maintenance:** Maintain upstream stormwater inlet screens and pre-monsoon desilting schedules to sustain storage capacity across both basins.",
        "3. **Riparian Buffer Protection:** Monitor surrounding 250 m riparian NDBI/NDVI indices to limit impervious encroachment and preserve runoff quality.",
        "4. **Empirical Field Verification:** Supplement optical satellite monitoring with periodic on-site DGPS perimeter checks, bathymetric depth sounding, and water-quality (DO, pH, TDS) sampling.\n",
    ])

    content = "\n".join(md)
    if output_path:
        out_file = Path(output_path)
        out_file.parent.mkdir(parents=True, exist_ok=True)
        with open(out_file, "w", encoding="utf-8") as f:
            f.write(content)
    return content

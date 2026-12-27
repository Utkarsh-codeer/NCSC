"""
Societal Report & Civic Action Dossier Generator.
Assembles satellite telemetry, statistical trend results, rainfall decoupling proofs,
ground-truth validation, and IKS community memory into an actionable civic report.
"""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional


def generate_societal_dossier(
    site_info: Dict[str, Any],
    trend_results: Dict[str, Any],
    slope_results: Dict[str, Any],
    rainfall_results: Dict[str, Any],
    ground_truth_results: Optional[Dict[str, Any]] = None,
    iks_metrics: Optional[Dict[str, Any]] = None,
    output_path: Optional[str] = None,
) -> str:
    """
    Generate an automated, standardized Water Body Health & Restoration Dossier.

    Parameters:
        site_info: Dictionary containing name, district, state, coordinates.
        trend_results: Output dictionary from compute_mann_kendall_test.
        slope_results: Output dictionary from compute_sens_slope.
        rainfall_results: Output dictionary from correlate_water_with_rainfall.
        ground_truth_results: Output dictionary from compute_ground_truth_validation.
        iks_metrics: Output dictionary from analyze_iks_interviews.
        output_path: Optional file path to save the generated markdown dossier.

    Returns:
        str: Formatted Markdown text of the Civic Action Dossier.
    """
    site_name = site_info.get("name", "Local Community Water Body")
    district = site_info.get("district", "Local District")
    state = site_info.get("state", "State")
    now_str = datetime.now().strftime("%d %B %Y")

    trend_str = trend_results.get("trend", "no_trend").upper()
    p_val = trend_results.get("p_value", 1.0)
    z_score = trend_results.get("z_score", 0.0)
    sens_slope = slope_results.get("sens_slope", 0.0)
    loss_pct = slope_results.get("annual_loss_pct", 0.0)

    r_val = rainfall_results.get("pearson_r", 0.0)
    r_pval = rainfall_results.get("pearson_p_value", 1.0)
    decoupled = rainfall_results.get("decoupling_detected", False)

    md = []
    md.append(f"# JalDrishti: Water Body Health & Civic Action Dossier")
    md.append(f"**Target Site**: {site_name}, District {district}, {state}")
    md.append(f"**Report Generated**: {now_str} | **Project**: NCSC 2026–2027 (Senior Category)")
    md.append(f"**Compliance Mandate**: Supreme Court of India (*Hinch Lal Tiwari vs. Kamala Devi, 2001*)\n")
    md.append(f"---\n")

    # Section 1: Executive Summary
    md.append(f"## 1. Executive Summary & Diagnostic Verdict")
    md.append(f"An empirical 10-year environmental intelligence assessment (2016–2026) was conducted combining Copernicus Sentinel-2 (10m) multi-spectral satellite remote sensing, non-parametric statistical testing, and community ground-truthing.\n")
    md.append(f"| Indicator | Assessed Value | Technical / Societal Interpretation |")
    md.append(f"| :--- | :--- | :--- |")
    md.append(f"| **10-Year Monotonic Trend** | **{trend_str}** ($Z = {z_score:.2f}, p = {p_val:.4f}$) | {trend_results.get('interpretation', 'N/A')} |")
    md.append(f"| **Rate of Physical Loss (Sen's Slope)** | **{sens_slope:,.1f} m²/year** ({loss_pct:.2f}%/yr) | Robust median annual change in open surface water extent. |")
    md.append(f"| **Monsoon Rainfall Correlation** | **$r = {r_val:.2f}$** ($p = {r_pval:.4f}$) | {'Decoupled from rainfall (Anthropogenic stress suspected)' if decoupled else 'Coupled with precipitation cycles'} |")
    
    if ground_truth_results:
        pct_err = ground_truth_results.get("percentage_error", 0.0)
        md.append(f"| **Ground-Truth Validation Error** | **{pct_err:.2f}%** | Empirical waterline GPS perimeter walk error vs satellite mask. |")

    md.append(f"\n---\n")

    # Section 2: Detailed Evidence Breakdown
    md.append(f"## 2. Evidence of Degradation & Rainfall Decoupling")
    md.append(f"### 2.1 Trend Analysis (Mann-Kendall & Sen's Slope)")
    md.append(f"- **Statistical Test**: Non-parametric Mann-Kendall ($S = {trend_results.get('s_statistic', 0)}, \\text{{Var}}(S) = {trend_results.get('variance_s', 0):.1f}$).")
    md.append(f"- **Significance**: {'Statistically significant at alpha=0.05' if trend_results.get('is_significant', False) else 'Not statistically significant'}.")
    md.append(f"- **Physical Interpretation**: {trend_results.get('interpretation', '')}\n")

    md.append(f"### 2.2 Climate vs. Human-Impact Attribution")
    md.append(f"- **Pearson Correlation ($r$)**: {r_val:.3f} ($p = {r_pval:.4f}$, $R^2 = {rainfall_results.get('r_squared', 0.0):.3f}$).")
    md.append(f"- **Spearman Rank Correlation ($\\rho$)**: {rainfall_results.get('spearman_rho', 0.0):.3f}.")
    md.append(f"- **Scientific Conclusion**: {rainfall_results.get('scientific_interpretation', '')}\n")

    # Section 3: Ground-Truth & IKS Integration
    md.append(f"## 3. Ground Validation & Traditional Ecological Memory (IKS)")
    if ground_truth_results:
        md.append(f"### 3.1 Empirical Ground-Truthing")
        md.append(f"- **Satellite-Derived Area**: {ground_truth_results.get('satellite_area_m2', 0):,.1f} m² ({ground_truth_results.get('satellite_area_m2', 0)/10000.0:.2f} ha).")
        md.append(f"- **Physical Field Perimeter Area**: {ground_truth_results.get('ground_truth_area_m2', 0):,.1f} m² ({ground_truth_results.get('ground_truth_area_m2', 0)/10000.0:.2f} ha).")
        md.append(f"- **Scientific Assessment**: {ground_truth_results.get('scientific_explanation', '')}\n")

    if iks_metrics:
        md.append(f"### 3.2 Community Oral History Summary (Sub-Theme 5)")
        md.append(f"- **Respondents Interviewed**: {iks_metrics.get('total_respondents', 0)} multi-generational residents (Avg Age: {iks_metrics.get('average_age_years', 0)} yrs, Avg Residency: {iks_metrics.get('average_residency_years', 0)} yrs).")
        md.append(f"- **Traditional Functions Documented**: {iks_metrics.get('traditional_ecosystem_uses', {})}")
        md.append(f"- **Community-Identified Drivers**: {iks_metrics.get('suspected_causes_distribution', {})}\n")

    # Section 4: Actionable Recommendations for Local Governance
    md.append(f"## 4. Actionable Restoration Blueprint for Gram Panchayat & Local Authorities")
    md.append(f"Based on the empirical evidence, the following 4-point action plan is submitted for immediate administrative review under the *Mission Amrit Sarovar* / *MGNREGA* framework:\n")
    md.append(f"1. **Priority Desilting & Silt-Trap Creation**: Excavate localized siltation mounds along the primary inflow boundary to restore maximum water-holding capacity before the next monsoon season.")
    md.append(f"2. **Feeder Channel (*Nallah*) Unblocking**: Demarcate and clear obstructions along historical inlet channels identified through elder interviews.")
    md.append(f"3. **Ecological Perimeter Buffer**: Plant deep-root native trees (*Neem, Peepal, Banyan, Jamun*) along the surveyed GPS boundary to physically prevent shoreline encroachment and stabilize embankments.")
    md.append(f"4. **Citizen Science Monitoring Protocol**: Re-run the JalDrishti open-source pipeline bi-annually (post-monsoon in October, pre-monsoon in May) to track restoration progress.\n")

    md.append(f"---\n*Document compiled autonomously by the JalDrishti Environmental Intelligence System (Open Source — MIT License).*")

    content = "\n".join(md)

    if output_path:
        out_file = Path(output_path)
        out_file.parent.mkdir(parents=True, exist_ok=True)
        with open(out_file, "w", encoding="utf-8") as f:
            f.write(content)

    return content

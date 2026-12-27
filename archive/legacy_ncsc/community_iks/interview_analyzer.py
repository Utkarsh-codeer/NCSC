"""
IKS Elder Interview Qualitative Coding & Thematic Analysis Module.
Processes structured interviews with local community elders to extract
historical baselines, traditional water management practices (shramdaan, ahars),
and perceived drivers of decline.
"""

from pathlib import Path
from typing import Any, Dict, List, Union
import pandas as pd


def analyze_iks_interviews(csv_path: Union[str, Path]) -> Dict[str, Any]:
    """
    Parse and analyze the structured community elder interview dataset.

    Expected CSV Columns:
    - respondent_id: Anonymous ID (e.g. RESP_01)
    - age: Integer age (years)
    - residency_years: Years lived in vicinity
    - historical_persistence: 'perennial' / 'seasonal' / 'ephemeral'
    - traditional_uses: Semicolon-separated list (e.g., 'drinking;irrigation;puja')
    - perceived_shrinkage: 'severe' / 'moderate' / 'slight' / 'none'
    - suspected_cause: 'catchment_blocked' / 'encroachment' / 'siltation' / 'less_rain'
    - traditional_practices_recalled: Free text description of community care

    Returns:
        Dict containing qualitative metrics, respondent demographics, and thematic distributions.
    """
    path = Path(csv_path)
    if not path.is_file():
        raise FileNotFoundError(f"Interview CSV file not found: {csv_path}")

    df = pd.read_csv(path)
    total_respondents = len(df)
    if total_respondents == 0:
        return {"total_respondents": 0, "summary": "No interview records found."}

    avg_age = float(df["age"].mean()) if "age" in df.columns else 0.0
    avg_residency = float(df["residency_years"].mean()) if "residency_years" in df.columns else 0.0

    # Thematic distributions
    shrinkage_dist = df["perceived_shrinkage"].value_counts().to_dict() if "perceived_shrinkage" in df.columns else {}
    causes_dist = df["suspected_cause"].value_counts().to_dict() if "suspected_cause" in df.columns else {}
    persistence_dist = df["historical_persistence"].value_counts().to_dict() if "historical_persistence" in df.columns else {}

    # Traditional uses frequency
    uses_list = []
    if "traditional_uses" in df.columns:
        for val in df["traditional_uses"].dropna():
            for item in str(val).split(";"):
                uses_list.append(item.strip().lower())
    uses_series = pd.Series(uses_list).value_counts().to_dict()

    # Check whether verifiable consent records exist alongside the interview CSV
    consent_file = path.parent / "consent_records.md"
    verified_field_data = bool(consent_file.is_file() and consent_file.stat().st_size > 0)

    return {
        "total_respondents": total_respondents,
        "verified_field_data": verified_field_data,
        "provenance_note": (
            "Verified field survey with consent records."
            if verified_field_data
            else "UNVERIFIED / TEMPLATE DATA (no consent_records.md found; excluded from scientific claims)."
        ),
        "average_age_years": round(avg_age, 1),
        "average_residency_years": round(avg_residency, 1),
        "perceived_shrinkage_distribution": shrinkage_dist,
        "suspected_causes_distribution": causes_dist,
        "historical_persistence_distribution": persistence_dist,
        "traditional_ecosystem_uses": uses_series,
    }


def generate_iks_thematic_summary(iks_metrics: Dict[str, Any]) -> str:
    """
    Generate a formatted markdown text summary of IKS findings for the final report.
    """
    n = iks_metrics.get("total_respondents", 0)
    if n == 0:
        return "No community oral history records available."

    age = iks_metrics.get("average_age_years", 0)
    res = iks_metrics.get("average_residency_years", 0)
    shrink_dist = iks_metrics.get("perceived_shrinkage_distribution", {})
    causes_dist = iks_metrics.get("suspected_causes_distribution", {})

    lines = [
        f"- **Survey Sample Size**: {n} local elders (Average Age: {age} years, Average Residency: {res} years).",
        f"- **Historical Memory**: {iks_metrics.get('historical_persistence_distribution', {})}",
        f"- **Perceived Shrinkage**: {shrink_dist}",
        f"- **Community-Identified Drivers**: {causes_dist}",
        f"- **Documented Traditional Uses**: {iks_metrics.get('traditional_ecosystem_uses', {})}",
    ]
    return "\n".join(lines)

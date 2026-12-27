"""
Future Predictive Forecasting & Basin-Bounded Trajectory Modeling Module.
Extrapolates historical satellite observations with 95% confidence/prediction bounds
and physical basin area limits.
"""

from typing import Any, Dict, List, Optional, Union
import numpy as np
from scipy import stats


def compute_future_projections(
    years_historical: Union[List[int], np.ndarray],
    water_area_historical: Union[List[float], np.ndarray],
    target_future_years: Optional[List[int]] = None,
    critical_threshold_pct: float = 25.0,
    max_capacity_m2: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Project water surface extent under Business-as-Usual linear extrapolation with 95% CIs
    and physical basin capacity bounding.
    """
    x = np.asarray(years_historical, dtype=np.float64)
    y = np.asarray(water_area_historical, dtype=np.float64)

    if len(x) != len(y):
        raise ValueError(f"Length mismatch: years ({len(x)}) vs water_area ({len(y)})")
    if len(x) < 3:
        raise ValueError("At least 3 historic data points required for future projection.")

    if target_future_years is None:
        last_year = int(x[-1])
        target_future_years = list(range(last_year + 1, last_year + 10))

    n = len(x)
    slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
    y_hat = slope * x + intercept
    residuals = y - y_hat
    s_err = np.sqrt(np.sum(residuals ** 2) / (n - 2)) if n > 2 else 0.0
    x_mean = np.mean(x)
    s_xx = np.sum((x - x_mean) ** 2)
    t_crit = float(stats.t.ppf(0.975, df=max(1, n - 2)))

    baseline_area = float(y[0])
    current_area = float(y[-1])
    critical_threshold_m2 = float(baseline_area * (critical_threshold_pct / 100.0))

    projections = {}
    projections_bounded = {}
    ci_95 = {}
    collapse_year = None
    extinction_year = None

    for fut_yr in target_future_years:
        pred = float(slope * fut_yr + intercept)
        # 95% prediction interval half-width
        se_pred = s_err * np.sqrt(1.0 + (1.0 / n) + ((fut_yr - x_mean) ** 2) / max(s_xx, 1e-12))
        half_w = t_crit * se_pred

        pred_clamped = max(0.0, pred)
        pred_cap = min(max_capacity_m2, pred_clamped) if max_capacity_m2 is not None else pred_clamped

        projections[fut_yr] = round(pred_clamped, 1)
        projections_bounded[fut_yr] = round(pred_cap, 1)
        ci_95[fut_yr] = [round(max(0.0, pred - half_w), 1), round(max(0.0, pred + half_w), 1)]

        if collapse_year is None and pred_clamped <= critical_threshold_m2:
            collapse_year = int(fut_yr)
        if extinction_year is None and pred_clamped <= 0.0:
            extinction_year = int(fut_yr)

    if extinction_year is None and slope < 0:
        extinction_year = int(np.ceil(-intercept / slope))
    if collapse_year is None and slope < 0:
        collapse_year = int(np.ceil((critical_threshold_m2 - intercept) / slope))

    exceeds_capacity = bool(max_capacity_m2 is not None and any(v > max_capacity_m2 for v in projections.values()))

    if slope < 0:
        interp = (
            f"Linear extrapolation indicates contraction at {abs(slope):,.1f} m²/year (R² = {r_value**2:.3f}), "
            f"reaching critical threshold (< {critical_threshold_pct}%) by {collapse_year or '2035+'}."
        )
    else:
        cap_note = (
            f" Unbounded linear extrapolation exceeds mapped basin capacity ({max_capacity_m2:,.0f} m²), "
            f"indicating post-recovery stabilization rather than unbounded expansion."
            if exceeds_capacity else ""
        )
        interp = (
            f"Observed linear trend is positive (+{slope:,.1f} m²/year, R² = {r_value**2:.3f}). "
            f"No near-term drying horizon projected under current trend.{cap_note}"
        )

    return {
        "baseline_area_m2": round(baseline_area, 1),
        "current_area_m2": round(current_area, 1),
        "annual_rate_m2_yr": round(float(slope), 2),
        "r_squared": round(float(r_value ** 2), 4),
        "p_value": round(float(p_value), 5),
        "critical_threshold_m2": round(critical_threshold_m2, 1),
        "max_capacity_m2": round(max_capacity_m2, 1) if max_capacity_m2 is not None else None,
        "exceeds_physical_capacity": exceeds_capacity,
        "collapse_year": collapse_year,
        "extinction_year": extinction_year,
        "projections_by_year": projections,
        "projections_basin_bounded_m2": projections_bounded,
        "prediction_intervals_95_m2": ci_95,
        "projection_interpretation": interp,
    }

"""
Meteorological Correlation, Decoupling, and Multivariate Climate Regression Module.
Pairs water surface extent with NASA POWER / IMD precipitation, air temperature,
and relative humidity to separate climatic fluctuations from anthropogenic influences.
"""

from typing import Any, Dict, List, Optional, Union
import numpy as np
import pandas as pd
from scipy import stats


def correlate_water_with_rainfall(
    water_series: Union[List[float], np.ndarray, pd.Series],
    rainfall_series: Union[List[float], np.ndarray, pd.Series],
    years: Optional[List[int]] = None,
    decoupling_r_threshold: float = 0.35,
    alpha: float = 0.05,
) -> Dict[str, Union[float, str, bool, int]]:
    """
    Compute Pearson and Spearman correlation between water extent and rainfall.

    Note: Decoupling requires BOTH weak magnitude (|r| < decoupling_r_threshold)
    OR statistical non-significance (p >= alpha) or negative/weak linkage.
    Specifically, decoupling_detected = (abs(pearson_r) < decoupling_r_threshold) or (pearson_r <= 0 and pearson_p >= alpha).
    """
    w = np.asarray(water_series, dtype=np.float64)
    r = np.asarray(rainfall_series, dtype=np.float64)

    if len(w) != len(r):
        raise ValueError(f"Length mismatch: water_series has {len(w)} points, rainfall_series has {len(r)} points.")

    if len(w) < 3:
        raise ValueError("At least 3 annual points required for correlation analysis.")

    valid = ~(np.isnan(w) | np.isnan(r))
    w_clean = w[valid]
    r_clean = r[valid]

    if len(w_clean) < 3:
        raise ValueError("Fewer than 3 valid non-NaN pairs available for correlation.")

    pearson_r, pearson_p = stats.pearsonr(w_clean, r_clean)
    spearman_rho, spearman_p = stats.spearmanr(w_clean, r_clean)
    r_squared = float(pearson_r ** 2)

    # Fixed sign bug: check |r| < threshold (a strong negative r = -0.80 would NOT be "decoupled")
    is_decoupled = bool(abs(pearson_r) < decoupling_r_threshold or (pearson_r < 0 and pearson_p >= alpha))

    if pearson_r >= 0.60 and pearson_p < alpha:
        interp = (
            f"Strong positive correlation (r = {pearson_r:.3f}, p = {pearson_p:.4f}). "
            f"Water body surface extent tracks seasonal monsoon rainfall."
        )
    elif pearson_r <= -0.60 and pearson_p < alpha:
        interp = (
            f"Statistically significant inverse correlation (r = {pearson_r:.3f}, p = {pearson_p:.4f}). "
            f"Requires investigation of confounding secular trends or reservoir operations."
        )
    elif is_decoupled:
        interp = (
            f"Weak / non-significant correlation (r = {pearson_r:.3f}, p = {pearson_p:.4f}, R² = {r_squared:.3f}). "
            f"Water extent variability is statistically decoupled from direct same-year precipitation, "
            f"consistent with dominant non-climatic or reservoir-management controls."
        )
    else:
        interp = (
            f"Moderate correlation (r = {pearson_r:.3f}, p = {pearson_p:.4f}). "
            f"Water body exhibits a hybrid response influenced by both rainfall and management factors."
        )

    return {
        "pearson_r": float(pearson_r),
        "pearson_p_value": float(pearson_p),
        "spearman_rho": float(spearman_rho),
        "spearman_p_value": float(spearman_p),
        "r_squared": float(r_squared),
        "decoupling_detected": is_decoupled,
        "n_years": int(len(w_clean)),
        "scientific_interpretation": interp,
    }


def compute_multivariate_climate_analysis(
    water_series: Union[List[float], np.ndarray],
    climate_variables: Dict[str, Union[List[float], np.ndarray]],
    alpha: float = 0.05,
) -> Dict[str, Any]:
    """
    Evaluate pairwise Pearson/Spearman correlations and standardized multiple OLS regression
    across multiple meteorological drivers (e.g., precipitation, air temperature, relative humidity).
    """
    y = np.asarray(water_series, dtype=np.float64)
    var_names = list(climate_variables.keys())
    if not var_names:
        raise ValueError("climate_variables must not be empty.")

    X_cols = [np.asarray(climate_variables[k], dtype=np.float64) for k in var_names]
    X = np.column_stack(X_cols)
    valid = ~np.isnan(y) & ~np.any(np.isnan(X), axis=1)
    y_c = y[valid]
    X_c = X[valid]
    n = len(y_c)
    p = X_c.shape[1]

    pairwise = {}
    for idx, name in enumerate(var_names):
        pr, pp = stats.pearsonr(y_c, X_c[:, idx])
        sr, sp = stats.spearmanr(y_c, X_c[:, idx])
        pairwise[name] = {
            "pearson_r": round(float(pr), 4),
            "pearson_p_value": round(float(pp), 4),
            "spearman_rho": round(float(sr), 4),
            "spearman_p_value": round(float(sp), 4),
            "r_squared": round(float(pr ** 2), 4),
            "significant": bool(pp < alpha),
        }

    # Multiple OLS regression (requires n > p + 1)
    regression = {}
    if n > p + 1:
        X_design = np.column_stack([np.ones(n), X_c])
        beta, _, _, _ = np.linalg.lstsq(X_design, y_c, rcond=None)
        y_hat = X_design @ beta
        ss_res = float(np.sum((y_c - y_hat) ** 2))
        ss_tot = float(np.sum((y_c - np.mean(y_c)) ** 2))
        r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 0.0
        adj_r2 = 1.0 - (1.0 - r2) * (n - 1) / (n - p - 1)
        ms_reg = (ss_tot - ss_res) / p
        ms_res = ss_res / (n - p - 1)
        f_stat = ms_reg / ms_res if ms_res > 0 else 0.0
        f_p = float(1.0 - stats.f.cdf(f_stat, p, n - p - 1))

        # Standardized coefficients
        y_std = np.std(y_c, ddof=1)
        std_betas = {}
        for idx, name in enumerate(var_names):
            x_std = np.std(X_c[:, idx], ddof=1)
            std_betas[name] = round(float(beta[idx + 1] * (x_std / y_std)), 4) if y_std > 0 else 0.0

        regression = {
            "n_samples": n,
            "n_predictors": p,
            "r_squared": round(float(r2), 4),
            "adjusted_r_squared": round(float(adj_r2), 4),
            "f_statistic": round(float(f_stat), 4),
            "f_p_value": round(float(f_p), 4),
            "intercept": round(float(beta[0]), 2),
            "coefficients": {name: round(float(beta[i + 1]), 4) for i, name in enumerate(var_names)},
            "standardized_betas": std_betas,
            "climate_model_significant": bool(f_p < alpha),
        }

    return {
        "n_samples": n,
        "pairwise_correlations": pairwise,
        "multiple_ols_regression": regression,
    }

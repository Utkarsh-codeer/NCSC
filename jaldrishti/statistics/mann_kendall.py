"""
Non-Parametric Mann-Kendall Trend Test Suite:
1. Original Mann-Kendall (Mann, 1945; Kendall, 1975)
2. Modified Mann-Kendall for Autocorrelated Data (Hamed & Rao, 1998)
3. Seasonal Mann-Kendall & Seasonal Sen's Slope (Hirsch, Slack & Smith, 1982)
"""

from typing import Any, Dict, List, Optional, Union
import numpy as np
from scipy import stats


def _compute_mk_s_and_var(x: np.ndarray) -> tuple[int, float]:
    """Compute Mann-Kendall S statistic and tie-adjusted variance for a 1D array (no NaNs)."""
    n = len(x)
    s = 0
    for k in range(n - 1):
        for j in range(k + 1, n):
            diff = x[j] - x[k]
            if diff > 0:
                s += 1
            elif diff < 0:
                s -= 1

    _, counts = np.unique(x, return_counts=True)
    tie_groups = counts[counts > 1]
    var_s = (n * (n - 1) * (2 * n + 5)) / 18.0
    if len(tie_groups) > 0:
        var_s -= float(np.sum(tie_groups * (tie_groups - 1) * (2 * tie_groups + 5)) / 18.0)
    return s, float(var_s)


def compute_mann_kendall_test(
    time_series: Union[List[float], np.ndarray],
    alpha: float = 0.05,
) -> Dict[str, Union[float, int, str, bool]]:
    """
    Perform the original Mann-Kendall non-parametric monotonic trend test from first principles.
    """
    x = np.asarray(time_series, dtype=np.float64)
    x = x[~np.isnan(x)]
    n = len(x)

    if n < 4:
        raise ValueError(f"Time series must contain at least 4 observations for Mann-Kendall test. Received {n}.")

    s, var_s = _compute_mk_s_and_var(x)
    std_s = np.sqrt(var_s) if var_s > 0 else 1e-12

    if s > 0:
        z = (s - 1) / std_s
    elif s < 0:
        z = (s + 1) / std_s
    else:
        z = 0.0

    p_value = 2.0 * (1.0 - stats.norm.cdf(abs(z)))
    total_pairs = (n * (n - 1)) / 2.0
    tau = s / total_pairs if total_pairs > 0 else 0.0

    is_sig = bool(p_value < alpha)
    trend = ("increasing" if z > 0 else "decreasing") if is_sig else "no_trend"

    if is_sig:
        interp = (
            f"Statistically significant {'upward' if trend == 'increasing' else 'downward'} trend detected "
            f"(Z = {z:.3f}, p = {p_value:.4f} < {alpha})."
        )
    else:
        interp = (
            f"No statistically significant monotonic trend detected (Z = {z:.3f}, p = {p_value:.4f} >= {alpha})."
        )

    return {
        "trend": trend,
        "p_value": float(p_value),
        "z_score": float(z),
        "tau": float(tau),
        "s_statistic": int(s),
        "variance_s": float(var_s),
        "is_significant": is_sig,
        "alpha": alpha,
        "n_samples": n,
        "interpretation": interp,
    }


def compute_modified_mann_kendall_hamed_rao(
    time_series: Union[List[float], np.ndarray],
    alpha: float = 0.05,
    max_lag: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Hamed & Rao (1998) Modified Mann-Kendall test correcting variance for serial autocorrelation.
    Detrends the series using Sen's slope before computing rank autocorrelation coefficients.
    """
    x = np.asarray(time_series, dtype=np.float64)
    x = x[~np.isnan(x)]
    n = len(x)
    if n < 4:
        raise ValueError(f"At least 4 observations required; received {n}.")

    base = compute_mann_kendall_test(x, alpha=alpha)
    s = base["s_statistic"]
    var_s = base["variance_s"]

    # Detrend with median pairwise slope (Sen's slope)
    slopes = [(x[j] - x[k]) / (j - k) for k in range(n - 1) for j in range(k + 1, n)]
    sen_b = float(np.median(slopes)) if slopes else 0.0
    detrended = x - sen_b * np.arange(n, dtype=np.float64)
    ranks = stats.rankdata(detrended)
    r_centered = ranks - np.mean(ranks)
    denom = float(np.sum(r_centered ** 2))

    # Compute rank autocorrelation up to max_lag (default n - 1 or n // 2, min 1)
    lag_limit = max_lag if max_lag is not None else max(1, min(n - 2, n // 2))
    z_crit = stats.norm.ppf(1.0 - alpha / 2.0)

    n_ns_ratio_sum = 0.0
    lag1_acf = 0.0
    significant_lags = []

    if denom > 0:
        for i in range(1, lag_limit + 1):
            num = float(np.sum(r_centered[:n - i] * r_centered[i:]))
            rho_i = num / denom
            if i == 1:
                lag1_acf = rho_i
            # Large-sample significance threshold for autocorrelation: +/- z_crit / sqrt(n)
            # Hamed & Rao (1998) threshold using 95% confidence limits
            if abs(rho_i) > (z_crit / np.sqrt(n)):
                significant_lags.append((i, round(rho_i, 4)))
                n_ns_ratio_sum += (n - i) * (n - i - 1) * (n - i - 2) * rho_i

    correction_factor = 1.0 + (2.0 / (n * (n - 1) * (n - 2))) * n_ns_ratio_sum
    correction_factor = max(0.1, correction_factor)  # Guard against pathological small-n negative correction
    var_s_mod = var_s * correction_factor
    std_s_mod = np.sqrt(var_s_mod)

    if s > 0:
        z_mod = (s - 1) / std_s_mod
    elif s < 0:
        z_mod = (s + 1) / std_s_mod
    else:
        z_mod = 0.0

    p_mod = float(2.0 * (1.0 - stats.norm.cdf(abs(z_mod))))
    is_sig_mod = bool(p_mod < alpha)
    trend_mod = ("increasing" if z_mod > 0 else "decreasing") if is_sig_mod else "no_trend"

    return {
        **base,
        "lag1_rank_autocorr": round(float(lag1_acf), 4),
        "significant_autocorr_lags": significant_lags,
        "variance_correction_factor": round(float(correction_factor), 4),
        "variance_s_modified": round(float(var_s_mod), 4),
        "z_score_modified": float(z_mod),
        "p_value_modified": p_mod,
        "is_significant_modified": is_sig_mod,
        "trend_modified": trend_mod,
    }


def compute_seasonal_mann_kendall(
    seasonal_data: Dict[str, Union[List[float], np.ndarray]],
    years: Optional[List[int]] = None,
    alpha: float = 0.05,
) -> Dict[str, Any]:
    """
    Hirsch, Slack & Smith (1982) Seasonal Mann-Kendall Test and Seasonal Sen's Slope.

    Parameters:
        seasonal_data: Mapping from season name (e.g. 'pre_monsoon', 'post_monsoon') to
                       equal-length ordered yearly arrays (NaN allowed for missing observations).
    """
    if not seasonal_data:
        raise ValueError("seasonal_data must contain at least one season.")

    total_s = 0
    total_var_s = 0.0
    total_pairs = 0.0
    within_season_slopes: List[float] = []
    per_season_results: Dict[str, Any] = {}

    for season_name, vals in seasonal_data.items():
        arr = np.asarray(vals, dtype=np.float64)
        yr_arr = np.asarray(years, dtype=np.float64) if years is not None else np.arange(len(arr), dtype=np.float64)
        valid = ~np.isnan(arr)
        x = arr[valid]
        t = yr_arr[valid]
        m = len(x)
        if m < 3:
            per_season_results[season_name] = {"n_samples": m, "status": "insufficient_data"}
            continue

        s_g, var_g = _compute_mk_s_and_var(x)
        total_s += s_g
        total_var_s += var_g
        total_pairs += (m * (m - 1)) / 2.0

        season_slopes = []
        for k in range(m - 1):
            for j in range(k + 1, m):
                dt = t[j] - t[k]
                if dt != 0:
                    sl = float((x[j] - x[k]) / dt)
                    season_slopes.append(sl)
                    within_season_slopes.append(sl)

        std_g = np.sqrt(var_g) if var_g > 0 else 1e-12
        z_g = (s_g - 1) / std_g if s_g > 0 else ((s_g + 1) / std_g if s_g < 0 else 0.0)
        p_g = float(2.0 * (1.0 - stats.norm.cdf(abs(z_g))))

        per_season_results[season_name] = {
            "n_samples": m,
            "s_statistic": int(s_g),
            "variance_s": float(var_g),
            "z_score": float(z_g),
            "p_value": p_g,
            "is_significant": bool(p_g < alpha),
            "sens_slope": float(np.median(season_slopes)) if season_slopes else 0.0,
        }

    if total_var_s <= 0:
        raise ValueError("Insufficient valid observations across seasons for Seasonal Mann-Kendall.")

    std_total = np.sqrt(total_var_s)
    if total_s > 0:
        z_total = (total_s - 1) / std_total
    elif total_s < 0:
        z_total = (total_s + 1) / std_total
    else:
        z_total = 0.0

    p_total = float(2.0 * (1.0 - stats.norm.cdf(abs(z_total))))
    tau_total = float(total_s / total_pairs) if total_pairs > 0 else 0.0
    seasonal_sens_slope = float(np.median(within_season_slopes)) if within_season_slopes else 0.0
    is_sig = bool(p_total < alpha)
    trend = ("increasing" if z_total > 0 else "decreasing") if is_sig else "no_trend"

    return {
        "trend": trend,
        "s_statistic": int(total_s),
        "variance_s": float(total_var_s),
        "z_score": float(z_total),
        "p_value": p_total,
        "tau": tau_total,
        "seasonal_sens_slope": seasonal_sens_slope,
        "is_significant": is_sig,
        "alpha": alpha,
        "n_seasons": len(seasonal_data),
        "per_season": per_season_results,
    }

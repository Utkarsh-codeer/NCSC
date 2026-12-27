"""
Non-Parametric Change-Point Detection Module (Pettitt, 1979).
Identifies whether and when an abrupt structural regime shift occurred in an
environmental time series without assuming normal distribution.
"""

from typing import Any, Dict, List, Optional, Union
import numpy as np


def compute_pettitt_test(
    time_series: Union[List[float], np.ndarray],
    years: Optional[Union[List[int], np.ndarray]] = None,
    alpha: float = 0.05,
) -> Dict[str, Any]:
    """
    Perform Pettitt's (1979) non-parametric single change-point test.

    Mathematical definition:
        U_{t,T} = sum_{i=1..t} sum_{j=t+1..T} sgn(x_i - x_j)
        K_T = max_{1 <= t < T} |U_{t,T}|
        p ≈ 2 * exp((-6 * K_T^2) / (T^3 + T^2))

    Returns:
        Dict with change_point_index (1-based split length), change_point_year,
        k_statistic, p_value, is_significant, pre_mean, post_mean, shift_m2, shift_pct.
    """
    x_raw = np.asarray(time_series, dtype=np.float64)
    valid = ~np.isnan(x_raw) & ~np.isinf(x_raw)
    x = x_raw[valid]
    valid_years = (
        np.asarray(years)[valid] if years is not None else None
    )
    T = len(x)
    if T < 5:
        raise ValueError(f"At least 5 observations required for Pettitt test; received {T}.")

    u_vals = np.zeros(T - 1, dtype=np.float64)
    for t in range(1, T):
        # Vectorized sign comparisons between prefix x[:t] and suffix x[t:]
        diffs = x[:t, None] - x[None, t:]
        u_vals[t - 1] = np.sum(np.sign(diffs))

    abs_u = np.abs(u_vals)
    best_idx = int(np.argmax(abs_u))  # 0-based into u_vals -> split after index best_idx (length best_idx+1)
    k_stat = float(abs_u[best_idx])
    p_value = float(min(1.0, 2.0 * np.exp((-6.0 * (k_stat ** 2)) / (T ** 3 + T ** 2))))

    split_len = best_idx + 1
    pre_seg = x[:split_len]
    post_seg = x[split_len:]
    pre_mean = float(np.mean(pre_seg))
    post_mean = float(np.mean(post_seg))
    shift_abs = post_mean - pre_mean
    shift_pct = (shift_abs / pre_mean * 100.0) if pre_mean != 0 else 0.0

    cp_year = int(valid_years[split_len]) if valid_years is not None else split_len

    return {
        "change_point_split_index": split_len,
        "change_point_year": cp_year,
        "k_statistic": k_stat,
        "u_series": [float(v) for v in u_vals],
        "p_value": p_value,
        "is_significant": bool(p_value < alpha),
        "alpha": alpha,
        "pre_regime_mean": round(pre_mean, 2),
        "post_regime_mean": round(post_mean, 2),
        "regime_shift_abs": round(shift_abs, 2),
        "regime_shift_pct": round(shift_pct, 2),
    }


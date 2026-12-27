"""
Sen's Slope Robust Estimator Module (Sen, 1968; Gilbert, 1987).
Calculates median rate of change, annual percentage change relative to baseline,
and non-parametric 95% confidence interval bounds.
"""

from typing import Any, Dict, List, Optional, Union
import numpy as np
from scipy import stats


def compute_sens_slope(
    time_series: Union[List[float], np.ndarray],
    time_intervals: Optional[Union[List[float], np.ndarray]] = None,
    baseline_area: Optional[float] = None,
    alpha: float = 0.05,
) -> Dict[str, Any]:
    """
    Calculate Sen's slope estimator and non-parametric confidence interval.
    Note (Module K3): Uses 'annual_change_pct' (signed +/- %/yr) rather than 'annual_loss_pct'.
    """
    y = np.asarray(time_series, dtype=np.float64)
    if time_intervals is None:
        t = np.arange(len(y), dtype=np.float64)
    else:
        t = np.asarray(time_intervals, dtype=np.float64)
        if len(t) != len(y):
            raise ValueError("time_intervals must have same length as time_series.")

    valid = ~np.isnan(y)
    y = y[valid]
    t = t[valid]
    n = len(y)
    if n < 2:
        raise ValueError("At least 2 valid points required to compute Sen's slope.")

    pairwise_slopes = []
    for k in range(n - 1):
        for j in range(k + 1, n):
            dt = t[j] - t[k]
            if dt != 0:
                pairwise_slopes.append(float((y[j] - y[k]) / dt))

    slopes_arr = np.sort(np.asarray(pairwise_slopes, dtype=np.float64))
    N = len(slopes_arr)
    sen_slope = float(np.median(slopes_arr)) if N > 0 else 0.0

    # Gilbert (1987) / Sen (1968) rank-based 95% confidence interval
    var_s = (n * (n - 1) * (2 * n + 5)) / 18.0
    z_crit = float(stats.norm.ppf(1.0 - alpha / 2.0))
    c_alpha = z_crit * np.sqrt(var_s)
    m1 = max(0, int(np.floor((N - c_alpha) / 2.0)))
    m2 = min(N - 1, int(np.ceil((N + c_alpha) / 2.0)))
    ci_lower = float(slopes_arr[m1]) if N > 0 else 0.0
    ci_upper = float(slopes_arr[m2]) if N > 0 else 0.0

    base = baseline_area if baseline_area is not None else float(y[0])
    annual_change_pct = float((sen_slope / base) * 100.0) if base > 0 else 0.0

    return {
        "sens_slope": sen_slope,
        "ci_95_lower": ci_lower,
        "ci_95_upper": ci_upper,
        "annual_change_pct": annual_change_pct,
        "n_pairwise_slopes": N,
    }

"""
Sen's Slope Robust Estimator Module (Sen, 1968).
Calculates the median rate of change (m^2/year or percentage/year) across all pairwise points,
providing an outlier-resistant alternative to ordinary least squares linear regression.
"""

from typing import Dict, List, Optional, Union
import numpy as np


def compute_sens_slope(
    time_series: Union[List[float], np.ndarray],
    time_intervals: Optional[Union[List[float], np.ndarray]] = None,
    baseline_area: Optional[float] = None,
) -> Dict[str, float]:
    """
    Calculate Sen's slope estimator.

    Parameters:
        time_series (Union[List[float], np.ndarray]): 1D array of area values (e.g. m^2).
        time_intervals (Optional[Union[List[float], np.ndarray]]): Time steps (e.g. years [2016, 2017, ...]).
            If None, uses unit time steps [0, 1, 2, ...].
        baseline_area (Optional[float]): Baseline initial area to calculate annual percentage loss.

    Returns:
        Dict containing:
            - slope: Median rate of change per unit time (e.g. m^2/year)
            - annual_loss_pct: Annual percentage change relative to baseline
            - n_pairwise_slopes: Total number of pairwise slopes computed
    """
    y = np.asarray(time_series, dtype=np.float64)
    n = len(y)

    if n < 2:
        raise ValueError("At least 2 points required to compute Sen's slope.")

    if time_intervals is None:
        t = np.arange(n, dtype=np.float64)
    else:
        t = np.asarray(time_intervals, dtype=np.float64)
        if len(t) != n:
            raise ValueError("time_intervals must have same length as time_series.")

    pairwise_slopes = []
    for k in range(n - 1):
        for j in range(k + 1, n):
            dt = t[j] - t[k]
            if dt != 0:
                dy = y[j] - y[k]
                pairwise_slopes.append(dy / dt)

    if len(pairwise_slopes) == 0:
        sen_slope = 0.0
    else:
        sen_slope = float(np.median(pairwise_slopes))

    # Calculate percentage loss if baseline is provided
    base = baseline_area if baseline_area is not None else float(y[0])
    annual_loss_pct = float((sen_slope / base) * 100.0) if base > 0 else 0.0

    return {
        "sens_slope": sen_slope,
        "annual_loss_pct": annual_loss_pct,
        "n_pairwise_slopes": len(pairwise_slopes),
    }

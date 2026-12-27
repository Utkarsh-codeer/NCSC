"""
Statistical analysis package for non-parametric trend detection, change-point analysis,
and meteorological correlation.
"""

from .mann_kendall import (
    apply_holm_bonferroni,
    compute_mann_kendall_test,
    compute_modified_mann_kendall_hamed_rao,
    compute_seasonal_mann_kendall,
)
from .sens_slope import compute_sens_slope
from .rainfall_correlation import (
    correlate_water_with_rainfall,
    compute_multivariate_climate_analysis,
)
from .change_point import compute_pettitt_test
from .future_projections import compute_future_projections

__all__ = [
    "apply_holm_bonferroni",
    "compute_mann_kendall_test",
    "compute_modified_mann_kendall_hamed_rao",
    "compute_seasonal_mann_kendall",
    "compute_sens_slope",
    "correlate_water_with_rainfall",
    "compute_multivariate_climate_analysis",
    "compute_pettitt_test",
    "compute_future_projections",
]

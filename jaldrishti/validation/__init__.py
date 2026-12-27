"""
Validation and benchmarking package for ground-truth GPS comparison and model evaluation.
"""

from .ground_truth import compute_ground_truth_validation, parse_gpx_to_utm_polygon
from .model_comparison import benchmark_water_extraction_models

__all__ = [
    "compute_ground_truth_validation",
    "parse_gpx_to_utm_polygon",
    "benchmark_water_extraction_models",
]

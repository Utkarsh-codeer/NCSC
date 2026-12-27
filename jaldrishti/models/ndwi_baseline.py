"""
NDWI Baseline Water Extraction Module.
Extracts binary water mask using fixed-threshold index filtering (McFeeters, 1996).
"""

from typing import Dict, Tuple
import numpy as np


def extract_water_ndwi_baseline(
    ndwi_array: np.ndarray,
    threshold: float = 0.0,
    pixel_area_m2: float = 100.0,
) -> Tuple[np.ndarray, Dict[str, float]]:
    """
    Extract binary water mask using a fixed NDWI threshold.

    Parameters:
        ndwi_array (np.ndarray): 2D array of NDWI values.
        threshold (float): Classification threshold (default: 0.0).
        pixel_area_m2 (float): Area of each pixel in square meters (default: 100.0 for 10m S2).

    Returns:
        Tuple[np.ndarray, Dict[str, float]]:
            - binary_mask: uint8 array (1 for water, 0 for non-water)
            - metrics: dictionary containing pixel count, area_m2, area_ha
    """
    binary_mask = (ndwi_array > threshold).astype(np.uint8)
    water_pixels = int(np.sum(binary_mask))
    area_m2 = float(water_pixels * pixel_area_m2)
    area_ha = float(area_m2 / 10000.0)

    metrics = {
        "water_pixel_count": water_pixels,
        "water_area_m2": area_m2,
        "water_area_ha": area_ha,
        "threshold_used": threshold,
    }

    return binary_mask, metrics

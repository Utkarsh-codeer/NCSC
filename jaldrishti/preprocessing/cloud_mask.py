"""
Cloud and Cloud-Shadow Masking Module for Sentinel-2 MSI.
Implements:
1. QA60 Bitmask Filtering (Opaque and Cirrus Clouds)
2. SCL (Scene Classification Layer) Filtering
"""

import numpy as np


def mask_s2_clouds_qa60(qa60_band: np.ndarray) -> np.ndarray:
    """
    Generate a clear-sky boolean mask from Sentinel-2 QA60 band.
    Bit 10: Opaque clouds (1024)
    Bit 11: Cirrus clouds (2048)
    """
    opaque_clouds = (qa60_band & (1 << 10)) != 0
    cirrus_clouds = (qa60_band & (1 << 11)) != 0
    clear_sky_mask = ~(opaque_clouds | cirrus_clouds)
    return clear_sky_mask


def mask_s2_clouds_scl(scl_band: np.ndarray, exclude_nodata: bool = True) -> np.ndarray:
    """
    Generate a clear-sky boolean mask from Sentinel-2 Scene Classification Layer (SCL).
    Excluded SCL Class Values:
    - 0: No Data (when exclude_nodata=True)
    - 1: Saturated / Defective (when exclude_nodata=True)
    - 3: Cloud Shadows
    - 8: Cloud Medium Probability
    - 9: Cloud High Probability
    - 10: Thin Cirrus
    - 11: Snow / Ice

    Retained Valid Class Values:
    - 2: Cast Shadows / Dark Features (kept; shadowed urban/water evaluated via SWIR)
    - 4: Vegetation
    - 5: Not-vegetated (bare soil)
    - 6: Water
    - 7: Unclassified / Low Probability Cloud
    """
    invalid_classes = [3, 8, 9, 10, 11]
    if exclude_nodata:
        invalid_classes = [0, 1] + invalid_classes
    is_valid = ~np.isin(scl_band, invalid_classes)
    return is_valid

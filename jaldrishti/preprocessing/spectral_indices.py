"""
Spectral Indices & Sentinel-2 Radiometric Harmonization Module.
Implements vectorized NumPy calculations for:
1. NDWI (McFeeters, 1996)
2. MNDWI (Xu, 2006)
3. AWEI_sh (Feyisa et al., 2014)
4. NDVI (Rouse et al., 1974)
5. NDBI (Zha et al., 2003)
6. Sentinel-2 L2A Processing Baseline >= 04.00 radiometric offset harmonization.
"""

from typing import Any, Dict, List, Optional
import numpy as np


def harmonize_s2_l2a_reflectance(
    raw_band: np.ndarray,
    processing_baseline: Optional[str] = None,
    raster_bands_meta: Optional[List[Dict[str, Any]]] = None,
    nodata_value: int = 0,
) -> np.ndarray:
    """
    Convert Sentinel-2 L2A uint16 digital numbers to calibrated BOA reflectance [0.0, 1.0+].
    Handles ESA Processing Baseline >= 04.00 (+1000 DN / -0.1 reflectance offset) consistently
    against pre-04.00 scenes so cross-year spectral indices remain radiometrically comparable.
    """
    arr = raw_band.astype(np.float64)
    nodata_mask = raw_band == nodata_value

    scale = 0.0001
    offset = 0.0

    if raster_bands_meta and isinstance(raster_bands_meta, list) and len(raster_bands_meta) > 0:
        band_info = raster_bands_meta[0]
        scale = float(band_info.get("scale", 0.0001))
        offset = float(band_info.get("offset", 0.0))
    elif processing_baseline is not None:
        try:
            pb_num = float(processing_baseline)
            if pb_num >= 4.0:
                offset = -0.1
        except (TypeError, ValueError):
            pass

    refl = arr * scale + offset
    refl[nodata_mask] = np.nan
    return np.clip(refl, 0.0, None)


def compute_ndwi(green: np.ndarray, nir: np.ndarray, eps: float = 1e-8) -> np.ndarray:
    """
    Compute Normalized Difference Water Index (McFeeters, 1996).
    Formula: NDWI = (Green - NIR) / (Green + NIR)
    Sentinel-2 Bands: Green = B03, NIR = B08
    """
    g = green.astype(np.float64)
    n = nir.astype(np.float64)
    denom = g + n
    denom = np.where(np.abs(denom) < eps, np.sign(denom) * eps + eps, denom)
    ndwi = (g - n) / denom
    return np.clip(ndwi, -1.0, 1.0)


def compute_mndwi(green: np.ndarray, swir1: np.ndarray, eps: float = 1e-8) -> np.ndarray:
    """
    Compute Modified Normalized Difference Water Index (Xu, 2006).
    Formula: MNDWI = (Green - SWIR1) / (Green + SWIR1)
    Sentinel-2 Bands: Green = B03, SWIR1 = B11
    """
    g = green.astype(np.float64)
    s1 = swir1.astype(np.float64)
    denom = g + s1
    denom = np.where(np.abs(denom) < eps, np.sign(denom) * eps + eps, denom)
    mndwi = (g - s1) / denom
    return np.clip(mndwi, -1.0, 1.0)


def compute_awei_sh(
    blue: np.ndarray,
    green: np.ndarray,
    nir: np.ndarray,
    swir1: np.ndarray,
    swir2: np.ndarray,
) -> np.ndarray:
    """
    Compute Automated Water Extraction Index with Shadow Elimination (Feyisa et al., 2014).
    Formula: AWEI_sh = Blue + 2.5 * Green - 1.5 * (NIR + SWIR1) - 0.25 * SWIR2
    Sentinel-2 Bands: Blue = B02, Green = B03, NIR = B08, SWIR1 = B11, SWIR2 = B12
    """
    b = blue.astype(np.float64)
    g = green.astype(np.float64)
    n = nir.astype(np.float64)
    s1 = swir1.astype(np.float64)
    s2 = swir2.astype(np.float64)

    return b + 2.5 * g - 1.5 * (n + s1) - 0.25 * s2


def compute_ndvi(nir: np.ndarray, red: np.ndarray, eps: float = 1e-8) -> np.ndarray:
    """
    Compute Normalized Difference Vegetation Index (Rouse et al., 1974).
    Formula: NDVI = (NIR - Red) / (NIR + Red)
    Sentinel-2 Bands: NIR = B08, Red = B04
    """
    n = nir.astype(np.float64)
    r = red.astype(np.float64)
    denom = n + r
    denom = np.where(np.abs(denom) < eps, np.sign(denom) * eps + eps, denom)
    ndvi = (n - r) / denom
    return np.clip(ndvi, -1.0, 1.0)


def compute_ndbi(swir1: np.ndarray, nir: np.ndarray, eps: float = 1e-8) -> np.ndarray:
    """
    Compute Normalized Difference Built-up Index (Zha et al., 2003).
    Formula: NDBI = (SWIR1 - NIR) / (SWIR1 + NIR)
    Sentinel-2 Bands: SWIR1 = B11, NIR = B08
    """
    s1 = swir1.astype(np.float64)
    n = nir.astype(np.float64)
    denom = s1 + n
    denom = np.where(np.abs(denom) < eps, np.sign(denom) * eps + eps, denom)
    ndbi = (s1 - n) / denom
    return np.clip(ndbi, -1.0, 1.0)

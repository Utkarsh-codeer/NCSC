"""
Unit tests for spectral water index calculations (NDWI, MNDWI, AWEI).
Uses Python standard unittest for maximum compatibility.
"""

import math
import unittest
import numpy as np

from jaldrishti.preprocessing.spectral_indices import compute_awei_sh, compute_mndwi, compute_ndwi
from jaldrishti.models.ndwi_baseline import extract_water_ndwi_baseline


class TestSpectralIndices(unittest.TestCase):
    def test_compute_ndwi_pure_water(self):
        # Water: High Green (0.30), Low NIR (0.02)
        green = np.array([[0.30, 0.25]])
        nir = np.array([[0.02, 0.05]])
        ndwi = compute_ndwi(green, nir)

        self.assertEqual(ndwi.shape, (1, 2))
        self.assertGreater(ndwi[0, 0], 0.5)
        self.assertTrue(np.all(ndwi >= -1.0) and np.all(ndwi <= 1.0))

    def test_compute_ndwi_vegetation(self):
        # Vegetation: Low Green (0.10), High NIR (0.60)
        green = np.array([[0.10]])
        nir = np.array([[0.60]])
        ndwi = compute_ndwi(green, nir)

        self.assertLess(ndwi[0, 0], -0.5)

    def test_compute_mndwi(self):
        green = np.array([[0.20, 0.20]])
        swir1 = np.array([[0.01, 0.40]])
        mndwi = compute_mndwi(green, swir1)

        self.assertGreater(mndwi[0, 0], 0.5)
        self.assertLess(mndwi[0, 1], 0.0)

    def test_extract_water_ndwi_baseline(self):
        ndwi_grid = np.array([
            [0.4, 0.5, -0.2],
            [-0.1, 0.6, -0.8],
        ])
        mask, metrics = extract_water_ndwi_baseline(ndwi_grid, threshold=0.0, pixel_area_m2=100.0)

        self.assertEqual(mask.shape, (2, 3))
        self.assertEqual(metrics["water_pixel_count"], 3)
        self.assertEqual(metrics["water_area_m2"], 300.0)
        self.assertEqual(metrics["water_area_ha"], 0.03)


if __name__ == "__main__":
    unittest.main()

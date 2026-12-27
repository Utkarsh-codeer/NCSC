"""
Unit tests for Mann-Kendall trend tests, Sen's slope, and rainfall correlation.
Uses Python standard unittest for maximum compatibility.
"""

import math
import unittest
import numpy as np

from jaldrishti.statistics.mann_kendall import compute_mann_kendall_test
from jaldrishti.statistics.sens_slope import compute_sens_slope
from jaldrishti.statistics.rainfall_correlation import correlate_water_with_rainfall


class TestStatistics(unittest.TestCase):
    def test_mann_kendall_monotonic_decreasing(self):
        series = [100.0, 90.0, 80.0, 70.0, 60.0, 50.0, 40.0, 30.0, 20.0, 10.0]
        res = compute_mann_kendall_test(series, alpha=0.05)

        self.assertEqual(res["trend"], "decreasing")
        self.assertTrue(res["is_significant"])
        self.assertEqual(res["tau"], -1.0)
        self.assertLess(res["p_value"], 0.001)

    def test_mann_kendall_no_trend(self):
        series = [50.0, 52.0, 49.0, 51.0, 50.0, 48.0, 52.0, 50.0]
        res = compute_mann_kendall_test(series, alpha=0.05)

        self.assertEqual(res["trend"], "no_trend")
        self.assertFalse(res["is_significant"])
        self.assertGreater(res["p_value"], 0.05)

    def test_sens_slope_linear_drop(self):
        years = [2016, 2017, 2018, 2019, 2020]
        areas = [1000.0, 990.0, 980.0, 970.0, 960.0]
        res = compute_sens_slope(areas, time_intervals=years, baseline_area=1000.0)

        self.assertTrue(math.isclose(res["sens_slope"], -10.0, rel_tol=1e-3))
        self.assertTrue(math.isclose(res["annual_change_pct"], -1.0, rel_tol=1e-3))

    def test_rainfall_correlation_decoupling(self):
        water = [100.0, 90.0, 80.0, 70.0, 60.0, 50.0, 40.0, 30.0]
        rain = [850.0, 920.0, 810.0, 950.0, 880.0, 910.0, 830.0, 890.0]
        res = correlate_water_with_rainfall(water, rain)

        self.assertIn("pearson_r", res)
        self.assertIn("scientific_interpretation", res)
        self.assertTrue(res["decoupling_detected"])


if __name__ == "__main__":
    unittest.main()

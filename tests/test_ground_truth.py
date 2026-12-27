"""
Unit tests for ground-truth GPS polygon processing and error estimation.
Uses Python standard unittest for maximum compatibility.
"""

import math
import unittest
from shapely.geometry import Polygon
from jaldrishti.validation.ground_truth import (
    calculate_polygon_area_m2,
    compute_ground_truth_validation,
    project_coordinates_to_utm,
)


class TestGroundTruth(unittest.TestCase):
    def test_calculate_polygon_area_square(self):
        # 100m x 100m square in UTM metric space
        square_utm = [(0.0, 0.0), (100.0, 0.0), (100.0, 100.0), (0.0, 100.0), (0.0, 0.0)]
        area = calculate_polygon_area_m2(square_utm)

        self.assertTrue(math.isclose(area, 10000.0, rel_tol=1e-3))  # 1 hectare = 10,000 m^2

    def test_ground_truth_validation_within_benchmark(self):
        sat_area = 10500.0
        ground_area = 10000.0
        res = compute_ground_truth_validation(sat_area, ground_area, max_acceptable_error_pct=15.0)

        self.assertEqual(res["absolute_error_m2"], 500.0)
        self.assertTrue(math.isclose(res["percentage_error"], 5.0, rel_tol=1e-3))
        self.assertTrue(res["is_within_benchmark"])

    def test_ground_truth_validation_exceeding_benchmark(self):
        sat_area = 12500.0
        ground_area = 10000.0
        res = compute_ground_truth_validation(sat_area, ground_area, max_acceptable_error_pct=15.0)

        self.assertTrue(math.isclose(res["percentage_error"], 25.0, rel_tol=1e-3))
        self.assertFalse(res["is_within_benchmark"])


if __name__ == "__main__":
    unittest.main()

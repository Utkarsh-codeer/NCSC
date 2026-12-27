"""
Comprehensive Unit & Integration Tests for JalDrishti Modules.
"""

import math
import unittest
import numpy as np

from jaldrishti.config import load_config
from jaldrishti.models.ndwi_baseline import extract_water_ndwi_baseline
from jaldrishti.models.random_forest_classifier import MultiSpectralRandomForest
from jaldrishti.preprocessing.cloud_mask import mask_s2_clouds_qa60, mask_s2_clouds_scl
from jaldrishti.preprocessing.spectral_indices import (
    compute_awei_sh,
    compute_mndwi,
    compute_ndbi,
    compute_ndvi,
    compute_ndwi,
    harmonize_s2_l2a_reflectance,
)
from jaldrishti.statistics.change_point import compute_pettitt_test
from jaldrishti.statistics.future_projections import compute_future_projections
from jaldrishti.statistics.mann_kendall import (
    compute_mann_kendall_test,
    compute_modified_mann_kendall_hamed_rao,
    compute_seasonal_mann_kendall,
)
from jaldrishti.statistics.rainfall_correlation import (
    compute_multivariate_climate_analysis,
    correlate_water_with_rainfall,
)
from jaldrishti.statistics.sens_slope import compute_sens_slope
from jaldrishti.validation.ground_truth import (
    calculate_polygon_area_m2,
    compute_ground_truth_validation,
    parse_gpx_to_utm_polygon,
)
from jaldrishti.validation.model_comparison import evaluate_predictions_dict


class TestConfigAndPreprocessing(unittest.TestCase):
    def test_load_config(self):
        cfg = load_config("config.yaml")
        self.assertEqual(cfg.project_name, "JalDrishti")
        self.assertEqual(cfg.ground_truth.target_crs, "EPSG:32644")
        self.assertEqual(cfg.site.osm_way_ids, [33099232, 33099233])

    def test_harmonize_s2_pb04_offset(self):
        raw = np.array([[0, 1500, 2000]], dtype=np.uint16)
        r_old = harmonize_s2_l2a_reflectance(raw, processing_baseline="02.12")
        r_new = harmonize_s2_l2a_reflectance(raw, processing_baseline="04.00")
        self.assertTrue(np.isnan(r_old[0, 0]))
        self.assertAlmostEqual(r_old[0, 1], 0.15, places=4)
        self.assertAlmostEqual(r_new[0, 1], 0.05, places=4)

    def test_cloud_masks(self):
        qa = np.array([0, 1024, 2048, 3072], dtype=np.uint16)
        self.assertListEqual(mask_s2_clouds_qa60(qa).tolist(), [True, False, False, False])

        scl = np.array([0, 3, 4, 6, 8, 9, 10], dtype=np.uint8)
        self.assertListEqual(mask_s2_clouds_scl(scl, exclude_nodata=True).tolist(), [False, False, True, True, False, False, False])

    def test_ndvi_and_ndbi(self):
        nir = np.array([[0.50, 0.10]])
        red = np.array([[0.10, 0.20]])
        swir1 = np.array([[0.20, 0.40]])
        ndvi = compute_ndvi(nir, red)
        ndbi = compute_ndbi(swir1, nir)
        self.assertGreater(ndvi[0, 0], 0.5)
        self.assertLess(ndbi[0, 0], 0.0)
        self.assertGreater(ndbi[0, 1], 0.5)


class TestExtendedStatistics(unittest.TestCase):
    def test_hamed_rao_modified_mk(self):
        series = [20.0, 21.0, 23.0, 22.0, 26.0, 30.0, 35.0, 41.0, 44.0, 46.0]
        res = compute_modified_mann_kendall_hamed_rao(series, alpha=0.05)
        self.assertIn("z_score_modified", res)
        self.assertIn("lag1_rank_autocorr", res)
        self.assertGreater(res["z_score"], 2.0)

    def test_seasonal_mann_kendall(self):
        seasonal = {
            "pre": [10.0, 12.0, 14.0, 16.0, 18.0, 20.0],
            "post": [20.0, 22.0, 24.0, 26.0, 28.0, 30.0],
        }
        res = compute_seasonal_mann_kendall(seasonal, years=[2020, 2021, 2022, 2023, 2024, 2025])
        self.assertEqual(res["trend"], "increasing")
        self.assertTrue(res["is_significant"])
        self.assertAlmostEqual(res["seasonal_sens_slope"], 2.0, places=3)

    def test_pettitt_change_point(self):
        series = [22000, 23000, 21000, 22500, 21500, 22200, 45000, 47000, 46000, 48000, 46500, 47200]
        years = list(range(2015, 2027))
        cp = compute_pettitt_test(series, years=years, alpha=0.05)
        self.assertEqual(cp["change_point_year"], 2021)
        self.assertTrue(cp["is_significant"])
        self.assertGreater(cp["post_regime_mean"], cp["pre_regime_mean"])

    def test_correlation_negative_not_decoupled(self):
        w = [100.0, 90.0, 80.0, 70.0, 60.0, 50.0]
        r = [10.0, 20.0, 30.0, 40.0, 50.0, 60.0]
        res = correlate_water_with_rainfall(w, r)
        self.assertLess(res["pearson_r"], -0.99)
        self.assertFalse(res["decoupling_detected"])

    def test_multivariate_climate(self):
        w = [10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0]
        clim = {
            "rain": [100, 200, 300, 400, 500, 600, 700],
            "temp": [31, 30, 31, 30, 31, 30, 31],
        }
        res = compute_multivariate_climate_analysis(w, clim)
        self.assertGreater(res["multiple_ols_regression"]["r_squared"], 0.99)

    def test_future_projections_bounded(self):
        yrs = [2016, 2017, 2018, 2019, 2020]
        areas = [20000.0, 25000.0, 30000.0, 35000.0, 40000.0]
        fp = compute_future_projections(yrs, areas, target_future_years=[2025, 2030], max_capacity_m2=54421.0)
        self.assertTrue(fp["exceeds_physical_capacity"])
        self.assertEqual(fp["projections_basin_bounded_m2"][2030], 54421.0)


class TestMLAndGPX(unittest.TestCase):
    def test_random_forest_with_nan_and_mask(self):
        rng = np.random.default_rng(42)
        X_train = np.vstack([
            rng.normal(0.8, 0.1, (30, 4)),
            rng.normal(0.1, 0.1, (30, 4)),
        ])
        y_train = np.array([1] * 30 + [0] * 30)
        rf = MultiSpectralRandomForest(n_estimators=10, feature_names=["f1", "f2", "f3", "f4"])
        metrics = rf.fit_with_explicit_split(X_train, y_train, X_train, y_train)
        self.assertGreater(metrics["cohen_kappa"], 0.8)

        raster = np.ones((3, 3, 4)) * 0.8
        raster[0, 0, 0] = np.nan
        mask = np.ones((3, 3), dtype=bool)
        mask[2, 2] = False
        pred, stats_m = rf.predict_raster(raster, valid_mask=mask)
        self.assertEqual(pred[0, 0], 0)
        self.assertEqual(pred[2, 2], 0)
        self.assertEqual(stats_m["water_pixel_count"], 7)

    def test_model_comparison_kappa(self):
        yt = np.array([1, 1, 0, 0, 1, 0])
        df = evaluate_predictions_dict(yt, {"M1": yt, "M2": np.array([1, 0, 0, 0, 1, 0])})
        self.assertEqual(df.loc[0, "Cohen Kappa"], 1.0)
        self.assertGreater(df.loc[1, "IoU (Water Class)"], 0.5)

    def test_osm_gpx_parses(self):
        poly, area = parse_gpx_to_utm_polygon("data/ground_truth/moti_jheel_perimeter.gpx")
        self.assertGreater(area, 20000.0)


if __name__ == "__main__":
    unittest.main()

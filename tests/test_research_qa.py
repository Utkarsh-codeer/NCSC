"""Comprehensive Research QA Test Suite (T1-T10).

Covers:
  T1: Spectral indices and ESA Processing Baseline >= 04.00 harmonization.
  T2: Pixel-area calculations and shoreline boundary uncertainty.
  T3: Coordinate reference system checks and WGS84 -> UTM 44N transforms.
  T4: Spatial mask disjointness and grid alignment across compartments.
  T5: Cloud masking (SCL) and missing-observation / NaN handling.
  T6: Independent reference checks for MK, Hamed-Rao, Seasonal MK, Sen's CI,
      Pettitt change-point, Holm-Bonferroni, and multivariate OLS diagnostics.
  T7: Pipeline module integration on provenance and independent validation metrics.
  T8: Regression verification of primary statistical and provenance outputs.
  T9: Clean provenance manifest generation and SHA-256 verification.
  T10: Scientific output integrity audit (no banned claims or future projections).
"""

import json
import math
from pathlib import Path

import numpy as np
import pytest

from jaldrishti.preprocessing.cloud_mask import mask_s2_clouds_qa60, mask_s2_clouds_scl
from jaldrishti.preprocessing.spectral_indices import (
    compute_awei_sh,
    compute_mndwi,
    compute_ndbi,
    compute_ndvi,
    compute_ndwi,
    harmonize_s2_l2a_reflectance,
)
from jaldrishti.provenance import (
    build_provenance_manifest,
    sha256_file,
    write_checksum_file,
)
from jaldrishti.spatial import (
    build_canonical_raster_masks,
    compute_boundary_uncertainty,
    load_validated_study_geometries,
    validate_crs_is_metric_utm,
)
from jaldrishti.statistics.change_point import compute_pettitt_test
from jaldrishti.statistics.mann_kendall import (
    apply_holm_bonferroni,
    compute_mann_kendall_test,
    compute_modified_mann_kendall_hamed_rao,
    compute_seasonal_mann_kendall,
)
from jaldrishti.statistics.rainfall_correlation import compute_multivariate_climate_analysis
from jaldrishti.statistics.sens_slope import compute_sens_slope
from jaldrishti.validation.independent_validation import compute_full_binary_metrics


REPO_ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# T1: Spectral-index formulas and S2 PB >= 04.00 harmonization
# ---------------------------------------------------------------------------
def test_t1_spectral_indices_and_pb04_harmonization():
    blue = np.array([0.10, 0.20], dtype=np.float32)
    green = np.array([0.30, 0.15], dtype=np.float32)
    red = np.array([0.10, 0.25], dtype=np.float32)
    nir = np.array([0.05, 0.45], dtype=np.float32)
    swir1 = np.array([0.02, 0.35], dtype=np.float32)
    swir2 = np.array([0.01, 0.20], dtype=np.float32)

    ndwi = compute_ndwi(green, nir)
    mndwi = compute_mndwi(green, swir1)
    ndvi = compute_ndvi(nir, red)
    ndbi = compute_ndbi(swir1, nir)
    awei = compute_awei_sh(blue, green, nir, swir1, swir2)

    assert np.isclose(ndwi[0], (0.30 - 0.05) / (0.30 + 0.05), atol=1e-5)
    assert np.isclose(mndwi[0], (0.30 - 0.02) / (0.30 + 0.02), atol=1e-5)
    assert np.isclose(ndvi[1], (0.45 - 0.25) / (0.45 + 0.25), atol=1e-5)
    assert np.isclose(ndbi[1], (0.35 - 0.45) / (0.35 + 0.45), atol=1e-5)
    expected_awei0 = 0.10 + 2.5 * 0.30 - 1.5 * (0.05 + 0.02) - 0.25 * 0.01
    assert np.isclose(awei[0], expected_awei0, atol=1e-5)

    # PB 02.14 (no -0.1000 offset) vs PB 05.09 (-0.1000 offset) + nodata=0 -> NaN
    raw = np.array([0, 1000, 3500], dtype=np.uint16)
    legacy = harmonize_s2_l2a_reflectance(raw, processing_baseline="02.14")
    modern = harmonize_s2_l2a_reflectance(raw, processing_baseline="05.09")
    assert np.isnan(legacy[0]) and np.isnan(modern[0])
    assert np.isclose(legacy[1], 0.10, atol=1e-5)
    assert np.isclose(modern[1], 0.00, atol=1e-5)
    assert np.isclose(modern[2], 0.25, atol=1e-5)


# ---------------------------------------------------------------------------
# T2: Pixel-area calculations & boundary mixed-pixel uncertainty
# ---------------------------------------------------------------------------
def test_t2_pixel_area_and_boundary_uncertainty():
    # 3x3 solid square of water pixels inside 5x5 grid: 9 water px, 8 edge px
    mask = np.zeros((5, 5), dtype=bool)
    mask[1:4, 1:4] = True
    unc = compute_boundary_uncertainty(mask, pixel_area_m2=100.0)
    assert unc["water_pixels"] == 9
    assert unc["boundary_pixels"] == 8
    assert unc["area_m2"] == 900.0
    assert np.isclose(unc["edge_uncertainty_rss_m2"], 50.0 * math.sqrt(8), atol=0.2)
    assert unc["edge_uncertainty_bound_m2"] == 400.0

    # Empty water mask yields zero area and zero uncertainty
    empty_unc = compute_boundary_uncertainty(np.zeros((4, 4), dtype=bool))
    assert empty_unc["area_m2"] == 0.0
    assert empty_unc["edge_uncertainty_rss_m2"] == 0.0


# ---------------------------------------------------------------------------
# T3: Coordinate reference system checks & WGS84 -> UTM 44N transform
# ---------------------------------------------------------------------------
def test_t3_crs_validation_and_utm_transform():
    validate_crs_is_metric_utm("EPSG:32644")
    with pytest.raises(ValueError):
        validate_crs_is_metric_utm("EPSG:4326")

    boundary_path = REPO_ROOT / "data" / "ground_truth" / "moti_jheel_osm_boundary.geojson"
    geoms = load_validated_study_geometries(
        boundary_path, target_crs="EPSG:32644", basin_buffer_m=10.0, riparian_buffer_m=250.0
    )
    assert geoms["crs"] == "EPSG:32644"
    rep = geoms["validation_report"]
    assert rep["compartment_overlap_m2"] == 0.0
    assert rep["buffer_riparian_overlap_m2"] == 0.0
    assert rep["geometries"]["south_compartment"]["is_valid"] is True
    assert rep["geometries"]["north_compartment"]["is_valid"] is True
    assert rep["geometries"]["combined_basin"]["is_valid"] is True
    assert 50000.0 <= rep["geometries"]["combined_basin"]["area_m2"] <= 60000.0
    assert 400000.0 <= geoms["south_compartment"].centroid.x <= 450000.0
    assert 2900000.0 <= geoms["south_compartment"].centroid.y <= 3000000.0


# ---------------------------------------------------------------------------
# T4: Spatial-mask consistency & strict compartment/ring disjointness
# ---------------------------------------------------------------------------
def test_t4_spatial_mask_consistency_and_disjointness():
    boundary_path = REPO_ROOT / "data" / "ground_truth" / "moti_jheel_osm_boundary.geojson"
    geoms = load_validated_study_geometries(
        boundary_path, target_crs="EPSG:32644", basin_buffer_m=10.0, riparian_buffer_m=250.0
    )
    masks = build_canonical_raster_masks(geoms, pixel_size_m=10.0)
    south = masks["south_mask"]
    north = masks["north_mask"]
    basin = masks["basin_mask"]
    buf10 = masks["basin_buf_mask"]
    ring = masks["riparian_ring_mask"]

    assert south.shape == north.shape == basin.shape == buf10.shape == ring.shape
    assert np.array_equal(basin, south | north)
    assert int(np.sum(south & north)) == 0
    assert np.all(basin <= buf10)
    # Critical check (B9 / E4): riparian ring MUST NOT intersect basin or buf10
    assert int(np.sum(buf10 & ring)) == 0
    assert int(np.sum(basin & ring)) == 0
    assert int(np.sum(basin)) > 500
    assert int(np.sum(buf10)) > int(np.sum(basin))


# ---------------------------------------------------------------------------
# T5: Cloud masking & missing / invalid satellite observations
# ---------------------------------------------------------------------------
def test_t5_cloud_masking_and_missing_data_handling():
    # SCL: 0=nodata, 1=saturated, 3=cloud_shadow, 4=veg, 5=bare, 6=water, 7=unclassified, 8/9/10=cloud/cirrus
    scl = np.array([0, 1, 3, 4, 5, 6, 7, 8, 9, 10], dtype=np.uint8)
    valid = mask_s2_clouds_scl(scl, exclude_nodata=True)
    expected = np.array([False, False, False, True, True, True, True, False, False, False])
    assert np.array_equal(valid, expected)

    qa60 = np.array([0, 1 << 10, 1 << 11], dtype=np.uint16)
    assert np.array_equal(mask_s2_clouds_qa60(qa60), np.array([True, False, False]))

    # Missing observations (NaNs) are dropped cleanly by MK, Sen, and Pettitt
    mk_nan = compute_mann_kendall_test([10.0, np.nan, 20.0, 30.0, np.nan, 40.0, 50.0])
    assert mk_nan["n_samples"] == 5 and mk_nan["s_statistic"] == 10
    sens_nan = compute_sens_slope([10.0, np.nan, 30.0, 40.0, 50.0], time_intervals=[1, 2, 3, 4, 5])
    assert np.isclose(sens_nan["sens_slope"], 10.0, atol=1e-6)
    pt_nan = compute_pettitt_test([10.0, np.nan, 11.0, 10.0, 50.0, 52.0, 51.0, 53.0])
    assert pt_nan["k_statistic"] > 0


# ---------------------------------------------------------------------------
# T6: Independent verification of statistical formulas
# ---------------------------------------------------------------------------
def test_t6_statistics_reference_values():
    # Tied MK variance: [10, 10, 20, 30, 30, 40], n=6, two tie groups of size 2
    # var_s = (6*5*17 - 2*(2*1*9)) / 18 = (510 - 36) / 18 = 474 / 18 = 26.3333...
    mk_tied = compute_mann_kendall_test([10, 10, 20, 30, 30, 40])
    assert np.isclose(mk_tied["variance_s"], 474.0 / 18.0, atol=1e-6)

    # Monotonic series exact MK, Sen CI, Seasonal MK
    mk_mono = compute_mann_kendall_test([10, 20, 30, 40, 50])
    assert mk_mono["s_statistic"] == 10
    assert np.isclose(mk_mono["tau"], 1.0)
    sens = compute_sens_slope([10, 20, 30, 40, 50], baseline_area=20.0)
    assert sens["sens_slope"] == 10.0
    assert sens["ci_95_lower"] == 10.0 and sens["ci_95_upper"] == 10.0
    assert sens["annual_change_pct"] == 50.0

    smk = compute_seasonal_mann_kendall({"MAM": [10, 20, 30, 40, 50], "OND": [15, 25, 35, 45, 55]})
    assert smk["s_statistic"] == 20
    assert smk["seasonal_sens_slope"] == 10.0

    # Hamed-Rao small-sample variance deflation safeguard on monotonic n=11
    hr = compute_modified_mann_kendall_hamed_rao(list(range(1, 12)))
    assert "small_sample_variance_deflation_warning" in hr
    assert hr["p_value_conservative"] >= hr["p_value_modified"]

    # Holm-Bonferroni reference check: p = {a: 0.01, b: 0.04, c: 0.03}
    # Sorted: a(0.01)*3=0.03, c(0.03)*2=0.06, b(0.04)*1=0.04 -> enforced monotone -> 0.06
    hb = apply_holm_bonferroni({"a": 0.01, "b": 0.04, "c": 0.03}, alpha=0.05)
    assert np.isclose(hb["a"]["holm_adjusted_p_value"], 0.03)
    assert np.isclose(hb["c"]["holm_adjusted_p_value"], 0.06)
    assert np.isclose(hb["b"]["holm_adjusted_p_value"], 0.06)
    assert hb["a"]["significant_after_holm"] is True and hb["b"]["significant_after_holm"] is False

    # OLS diagnostics
    ols = compute_multivariate_climate_analysis(
        [10, 20, 30, 40, 50, 60, 70, 80],
        {"rain": [1, 2, 3, 5, 4, 6, 8, 7], "temp": [25, 26, 25, 27, 28, 27, 29, 28]},
    )["multiple_ols_regression"]
    assert ols["df_model"] == 2 and ols["df_resid"] == 5
    assert "vif_multicollinearity" in ols and "durbin_watson" in ols["diagnostics"]


# ---------------------------------------------------------------------------
# T7 & T9: Independent validation metrics & provenance manifest verification
# ---------------------------------------------------------------------------
def test_t7_and_t9_validation_metrics_and_provenance(tmp_path: Path):
    y_true = np.array([1, 1, 1, 0, 0, 0])
    y_pred = np.array([1, 1, 0, 0, 0, 1])
    m = compute_full_binary_metrics(y_true, y_pred)
    assert np.isclose(m["precision"], 2 / 3, atol=1e-4)
    assert np.isclose(m["recall_sensitivity"], 2 / 3, atol=1e-4)
    assert np.isclose(m["specificity"], 2 / 3, atol=1e-4)
    assert np.isclose(m["iou"], 2 / 4, atol=1e-4)

    f1 = tmp_path / "input_a.txt"
    f1.write_text("moti_jheel_test\n", encoding="utf-8")
    digest = sha256_file(f1)
    assert len(digest) == 64

    chk = tmp_path / "checksums.sha256"
    write_checksum_file([f1], chk, tmp_path)
    assert digest in chk.read_text(encoding="utf-8")

    tmp_cfg = tmp_path / "config.yaml"
    tmp_cfg.write_text((REPO_ROOT / "config.yaml").read_text(encoding="utf-8"), encoding="utf-8")
    manifest = build_provenance_manifest(
        repo_root=tmp_path,
        config_path=tmp_cfg,
        input_files=[f1],
        output_files=[],
        step_records=[{"step": "test", "status": "ok", "duration_s": 0.1}],
        run_id="test-run",
        status="success",
    )
    assert manifest["run_id"] == "test-run"
    assert len(manifest["config_sha256"]) == 64


# ---------------------------------------------------------------------------
# T8 & T10: Regression and integrity audit of verified pipeline outputs
# ---------------------------------------------------------------------------
def test_t8_and_t10_pipeline_outputs_audit():
    analysis_path = REPO_ROOT / "outputs" / "reports" / "REAL_DATA_ANALYSIS.json"
    tables_path = REPO_ROOT / "outputs" / "tables" / "PUBLICATION_TABLES.md"
    ml_audit_path = REPO_ROOT / "outputs" / "reports" / "ML_AND_VALIDATION_AUDIT.json"

    assert analysis_path.exists(), "Missing outputs/reports/REAL_DATA_ANALYSIS.json; run run_pipeline.py first."
    assert tables_path.exists(), "Missing outputs/tables/PUBLICATION_TABLES.md"
    assert ml_audit_path.exists(), "Missing outputs/reports/ML_AND_VALIDATION_AUDIT.json"

    analysis_text = analysis_path.read_text(encoding="utf-8")
    tables_text = tables_path.read_text(encoding="utf-8")

    # Module K compliance: banned fields/claims must not appear
    assert "future_projections" not in analysis_text
    assert "annual_loss_pct" not in analysis_text
    assert "reservoir capacity" not in analysis_text.lower()
    assert "reservoir capacity" not in tables_text.lower()

    data = json.loads(analysis_text)
    assert len(data["post_monsoon_series"]) == 11
    assert len(data["pre_monsoon_series"]) == 11
    assert "2016" in data["post_monsoon_series"] and "2026" in data["post_monsoon_series"]
    assert len(data["limitations_register"]) >= 5
    assert "holm_bonferroni_primary_tests" in data
    assert "threshold_and_mask_sensitivity" in data

    ml_data = json.loads(ml_audit_path.read_text(encoding="utf-8"))
    assert "rf_awei_resolution" in ml_data
    assert "exploratory_yolo_audit" in ml_data

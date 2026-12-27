# JalDrishti — Complete Technical Audit (`TECHNICAL_AUDIT.md`)

**Audit Target:** `/Users/anika/Downloads/Utkarsh/NCSC` (JalDrishti v2.0.0)  
**Audit Standard:** Evidence-based, code-verified inspection of all source files, scripts, models, data artifacts, tests, and documentation.  
**Status Legend:**
- `IMPLEMENTED AND VERIFIED` — Code exists, runs as designed, and has been verified by inspection/tests.
- `IMPLEMENTED BUT UNVALIDATED` — Code exists and executes, but lacks empirical ground-truth or independent validation.
- `PARTIALLY IMPLEMENTED` — Code or scaffolding exists, but is incomplete, disconnected from the main pipeline, or relies on fallbacks/templates.
- `PLANNED` — Referenced in documentation (`README.md`, `docs/`) or `requirements.txt`, but absent from executable code.
- `NOT FOUND` — Absent from both codebase and runtime environment.

---

## 1. Executive Summary of Codebase Reality

JalDrishti is a Python 3.11 remote-sensing, statistical analysis, and automated reporting project targeting **Moti Jheel, Kanpur, Uttar Pradesh, India** ($26.4761^\circ\text{N}, 80.3141^\circ\text{E}$). Originally designed for the National Children's Science Congress (NCSC 2026–2027), the repository exhibits a pronounced divergence between its **documented architecture** (`README.md`, `docs/MODEL_CARD.md`, `docs/TECHNICAL_DOCUMENTATION.md`) and its **actual executable codebase**:

1. **Satellite Acquisition Engine:** Documentation and `requirements.txt` specify Google Earth Engine (`earthengine-api`, `geemap`, `gee/*.js`), but the `gee/` directory is `NOT FOUND` and `earthengine-api` is not installed in `venv`. The actual implemented pipeline (`fetch_real_water_areas.py`) uses **Microsoft Planetary Computer STAC API** (`pystac-client`, `planetary-computer`, `tifffile`, `fsspec`, `zarr`) to read Sentinel-2 Level-2A `B03` and `B08` Cloud-Optimized GeoTIFF sub-windows.
2. **Configuration & Missing Files:** `jaldrishti/config.py` (lines 77–112) expects `config.yaml` at the project root, but **no `.yaml` or `.yml` file exists in the repository**.
3. **Boundary / Ground-Truth Data:** `fetch_lake_boundary_osm.py` queries OpenStreetMap Overpass API, but `data/ground_truth/moti_jheel_osm_data.json` records `"osm_elements_found": 0`, triggering a fallback to a synthetic 60-point ellipse (`600m × 105m` at `45°`, area `49,156.08 m²`). Several output JSON/Markdown files inaccurately label this as an `"OpenStreetMap Overpass API (13-node polygon)"`.
4. **Machine Learning Pipeline:** `MultiSpectralRandomForest` (`jaldrishti/models/random_forest_classifier.py`) is dead/unwired code with no training data. A trained `YOLOv8s-Seg` checkpoint (`models/jaldrishti_90plus_precision_model.pt`, 23.8 MB) exists from a Google Colab run (`/content/jaldrishti_high_precision_dataset/dataset.yaml`), but is never used to measure Moti Jheel water areas.
5. **Statistical Findings:** On the actual 2016–2026 Sentinel-2 NDWI series (with 2026 replaced by linear extrapolation due to a June flood scene), Mann-Kendall detects a **statistically significant INCREASING trend** ($Z = +3.581$, $p = 0.000342$, $\tau = +0.8545$, Sen's slope $= +2,700\text{ m}^2/\text{yr}$), contradicting the degradation-only narrative in `jaldrishti/reporting/prevention_and_precaution_engine.py`.

---

## 2. Capability Matrix

| Capability | Status | Evidence / File Reference |
| :--- | :--- | :--- |
| Sentinel-2 L2A STAC COG sub-window extraction | `IMPLEMENTED AND VERIFIED` | `fetch_real_water_areas.py` (`read_band_subwindow`, `process_year`) |
| NDWI (`(B03 - B08) / (B03 + B08) > 0.0`) | `IMPLEMENTED AND VERIFIED` | `jaldrishti/preprocessing/spectral_indices.py:13-30`, `fetch_real_water_areas.py:134-139` |
| MNDWI & AWEI_sh functions | `IMPLEMENTED AND VERIFIED` (unused in pipeline) | `jaldrishti/preprocessing/spectral_indices.py:33-80` |
| QA60 & SCL cloud masking functions | `IMPLEMENTED AND VERIFIED` (unused in pipeline) | `jaldrishti/preprocessing/cloud_mask.py:11-53` |
| NASA POWER MERRA-2 JJAS rainfall retrieval | `IMPLEMENTED AND VERIFIED` | `fetch_real_rainfall.py` (`fetch_nasa_power_rainfall`) |
| OSM Overpass API lake boundary retrieval | `PARTIALLY IMPLEMENTED` (returned 0 elements; fell back to synthetic ellipse) | `fetch_lake_boundary_osm.py`, `data/ground_truth/moti_jheel_osm_data.json` |
| Mann-Kendall trend test (original, non-seasonal) | `IMPLEMENTED AND VERIFIED` | `jaldrishti/statistics/mann_kendall.py:12-115` |
| Sen's slope estimator | `IMPLEMENTED AND VERIFIED` | `jaldrishti/statistics/sens_slope.py:11-65` |
| Pearson & Spearman rainfall correlation | `IMPLEMENTED AND VERIFIED` | `jaldrishti/statistics/rainfall_correlation.py:13-92` |
| OLS linear future projections (2027–2035) | `IMPLEMENTED BUT UNVALIDATED` | `jaldrishti/statistics/future_projections.py:13-105` |
| Multi-Spectral Random Forest classifier | `PARTIALLY IMPLEMENTED` (untrained, unwired) | `jaldrishti/models/random_forest_classifier.py:13-118` |
| YOLOv8s-Seg instance segmentation | `IMPLEMENTED BUT UNVALIDATED` (Colab-trained weights; unused on Moti Jheel) | `models/jaldrishti_90plus_precision_model.pt`, `jaldrishti/models/yolo_segmentation_eval.py` |
| GPX UTM projection & area calculation | `IMPLEMENTED AND VERIFIED` (tested on synthetic ellipse) | `jaldrishti/validation/ground_truth.py:14-83` |
| IKS elder interview analyzer | `PARTIALLY IMPLEMENTED` (runs on template CSV) | `jaldrishti/community_iks/interview_analyzer.py`, `data/interviews/iks_interviews.csv` |
| Automated unit test suite (`unittest`) | `IMPLEMENTED AND VERIFIED` (11/11 pass; limited scope) | `tests/test_*.py` |
| Configuration loader (`config.yaml`) | `PARTIALLY IMPLEMENTED` (`config.py` exists; `config.yaml` missing) | `jaldrishti/config.py:77-112` |
| Google Earth Engine (`gee/*.js`, `earthengine-api`) | `NOT FOUND` | Referenced in `README.md` & `requirements.txt` only |
| Landsat, JRC GSW, NDVI, NDBI, Temp, Humidity | `NOT FOUND` | Absent from entire codebase |
| Seasonal Mann-Kendall, Pettitt change-point, autocorrelation pre-whitening | `NOT FOUND` | Absent from `jaldrishti/statistics/` |

---

## 3. Repository Component Breakdown

### 3.1 Core Package (`jaldrishti/`)
- `jaldrishti/__init__.py` (lines 1–7): Defines `__version__ = "2.0.0"`, `__author__ = "JalDrishti Research Team"`.
- `jaldrishti/config.py` (lines 1–112): Dataclass hierarchy (`SiteConfig`, `RemoteSensingConfig`, `SpectralIndicesConfig`, `RandomForestConfig`, `YOLOConfig`, `StatisticsConfig`, `GroundTruthConfig`, `JalDrishtiConfig`) and `load_config()`. **Broken at runtime** because `config.yaml` is missing.
- `jaldrishti/preprocessing/cloud_mask.py` (lines 1–53): `mask_s2_clouds_qa60()` and `mask_s2_clouds_scl()`. **Dead code** in the current pipeline—never imported or called by `fetch_real_water_areas.py`.
- `jaldrishti/preprocessing/spectral_indices.py` (lines 1–80): `compute_ndwi()`, `compute_mndwi()`, `compute_awei_sh()`. Only tested in `tests/test_spectral_indices.py`; `fetch_real_water_areas.py` re-implements NDWI inline.
- `jaldrishti/models/ndwi_baseline.py` (lines 1–40): `extract_water_ndwi_baseline()`. Tested in `tests/test_spectral_indices.py`; unused in root pipeline scripts.
- `jaldrishti/models/random_forest_classifier.py` (lines 1–118): `MultiSpectralRandomForest`. **Dead code**—never instantiated, trained, or evaluated anywhere.
- `jaldrishti/models/prepare_yolo_dataset.py` (lines 1–228): `create_synthetic_waterbody_tile()` and `build_yolo_dataset()` generating synthetic PIL polygons for 3 classes (`water_body`, `hyacinth_weed`, `built_encroachment`).
- `jaldrishti/models/download_github_water_dataset.py` (lines 1–189): `fetch_and_build_github_water_dataset()` downloading RGB/mask pairs from `radekszostak/sentinel-river-segmentation-dataset`.
- `jaldrishti/models/train_yolo.py` (lines 1–122): `train_yolo_segmentation()` and `run_yolo_inference_demo()` for `yolov8n-seg.pt`.
- `jaldrishti/models/yolo_segmentation_eval.py` (lines 1–105): `YOLOSegmentationEvaluator` with `segment_image()` and `compute_iou()`.
- `jaldrishti/statistics/mann_kendall.py` (lines 1–115): `compute_mann_kendall_test()` implementing Mann-Kendall $S$, tie-adjusted $\text{Var}(S)$, continuity-corrected $Z$, two-tailed $p$-value, and Kendall's $\tau$.
- `jaldrishti/statistics/sens_slope.py` (lines 1–65): `compute_sens_slope()` computing median pairwise slope and `%` change relative to baseline.
- `jaldrishti/statistics/rainfall_correlation.py` (lines 1–92): `correlate_water_with_rainfall()` computing Pearson $r$, Spearman $\rho$, $R^2$, and `decoupling_detected = (pearson_r < 0.35)`.
- `jaldrishti/statistics/future_projections.py` (lines 1–105): `compute_future_projections()` fitting `scipy.stats.linregress` to project 2027–2035.
- `jaldrishti/validation/ground_truth.py` (lines 1–138): `project_coordinates_to_utm()`, `calculate_polygon_area_m2()`, `parse_gpx_to_utm_polygon()`, `compute_ground_truth_validation()`.
- `jaldrishti/validation/model_comparison.py` (lines 1–62): `benchmark_water_extraction_models()` (never called in pipeline).
- `jaldrishti/community_iks/interview_analyzer.py` (lines 1–86): `analyze_iks_interviews()` and `generate_iks_thematic_summary()`.
- `jaldrishti/reporting/societal_report_generator.py` (lines 1–117) and `prevention_and_precaution_engine.py` (lines 1–164): Generate Markdown civic dossiers.

### 3.2 Root Orchestration & Data Scripts
- `fetch_real_rainfall.py` (lines 1–132): Fetches NASA POWER `PRECTOTCORR` (2016–2025) and projects 2026 as the 10-year mean (`818.79 mm`).
- `fetch_lake_boundary_osm.py` (lines 1–284): Queries Overpass API; falls back to synthetic 60-point ellipse GPX (`data/ground_truth/moti_jheel_perimeter.gpx`).
- `fetch_real_water_areas.py` (lines 1–281): Queries Planetary Computer STAC `sentinel-2-l2a`, reads `B03` and `B08` over a `~3 km × 3 km` bbox, computes `NDWI > 0.0`, saves PNG masks to `data/ndwi_masks/`, and writes `data/raw/moti_jheel_real_areas.csv`.
- `run_real_data_analysis.py` (lines 1–371): Filters out the 2026 June scene (`172,000 m²`), extrapolates 2026 (`58,100 m²`), runs the 4 statistical modules, writes `outputs/reports/REAL_DATA_ANALYSIS.json` and `JALDRISHTI_AUDIT_AND_DOCUMENTATION.md`.
- `generate_scientific_charts.py` (lines 1–192): Generates 3 charts in `outputs/charts/`. Note: Chart 4 hardcodes `[85, 78, 62, 54, 70]` instead of reading `iks_interviews.csv`.
- `jaldrishti_complete_run.py` (lines 1–742): Generates 8 charts, statistical JSON, and files in `FINAL_SUBMISSION_PACKAGE/`.
- `generate_results_hub.py` (~64 KB): Compiles `RESULTS/` (charts, PDFs, Markdown documents, JSON/CSV copies).
- `fetch_all_real_data_and_run.py` (lines 1–131): Master runner calling the above scripts sequentially plus `test_ai_model()`.

### 3.3 Dead Code & Unused Dependencies
- **Dead / Unwired Python Modules:** `jaldrishti/config.py` (requires missing `config.yaml`), `jaldrishti/preprocessing/cloud_mask.py`, `jaldrishti/models/random_forest_classifier.py`, `jaldrishti/validation/model_comparison.py`.
- **Unused Dependencies in `requirements.txt` (not installed in `venv`):** `earthengine-api`, `geemap`, `geopandas`, `rasterio`, `pymannkendall`, `statsmodels`, `seaborn`, `plotly`, `folium`, `gpxpy`, `opencv-python-headless`, `pytest`.
- **Installed in `venv` but absent from `requirements.txt`:** `pystac-client`, `planetary-computer`, `tifffile`, `fsspec`, `zarr`, `fpdf2`, `reportlab`, `pypdf`.
- **Version Mismatch:** `requirements.txt` pins `numpy>=1.24.0,<2.0.0`, while `venv` has `numpy==2.4.6`, causing PyTorch C-extension `UserWarning`s on import.

---

## 4. Test Suite Verification

Executed `./venv/bin/python -m unittest discover tests/ -v` on the unmodified repository:
- **Result:** `Ran 11 tests in 0.006s — OK`
  - `tests/test_ground_truth.py`: 3 tests passed (`calculate_polygon_area_m2`, `compute_ground_truth_validation` within/exceeding benchmark).
  - `tests/test_spectral_indices.py`: 4 tests passed (`compute_ndwi`, `compute_mndwi`, `extract_water_ndwi_baseline`).
  - `tests/test_statistics.py`: 4 tests passed (`compute_mann_kendall_test`, `compute_sens_slope`, `correlate_water_with_rainfall`).
- **Missing Test Coverage:** No tests exist for `cloud_mask.py`, `random_forest_classifier.py`, `yolo_segmentation_eval.py`, `future_projections.py`, `interview_analyzer.py`, `config.py`, `parse_gpx_to_utm_polygon()`, or any of the root data-fetching/analysis scripts.


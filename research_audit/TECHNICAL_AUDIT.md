# JalDrishti — Production Technical Audit (`TECHNICAL_AUDIT.md`)

**Audit Target:** `/Users/anika/Downloads/Utkarsh/NCSC` (JalDrishti v2.1.0, Post-Remediation State)  
**Audit Standard:** Code-verified, runtime-tested audit of all source files, models, data artifacts, tests, and outputs.

---

## 1. Executive Summary of Production Implementation

JalDrishti has been upgraded from an unclipped single-scene NDWI script with missing configuration and dead ML modules into a synchronized, reproducible, multi-sensor remote-sensing and statistical pipeline targeting **Moti Jheel, Kanpur Nagar, Uttar Pradesh, India** ($26.4761^\circ\text{N}, 80.3141^\circ\text{E}$; `EPSG:32644`).

Key remediations completed and verified:
1. **Centralized Configuration (`config.yaml`, `jaldrishti/config.py`):** Restored `config.yaml` and aligned dataclasses so all scripts load unified parameters.
2. **Authoritative Polygon Boundary (`fetch_lake_boundary_osm.py`):** Queries Overpass API for the twin reservoirs of Moti Jheel (`way 33099232` South `26,527.6 m²` + `way 33099233` North `27,893.3 m²`, combined `54,420.95 m²`), outputting GeoJSON (`data/ground_truth/moti_jheel_osm_boundary.geojson`) and dual-track GPX (`data/ground_truth/moti_jheel_perimeter.gpx`).
3. **Multi-Band, Radiometrically Harmonized, Cloud-Masked Seasonal Composites (`fetch_real_water_areas.py`):** Streams `B02, B03, B04, B08, B11, B12, SCL` from Microsoft Planetary Computer STAC (`sentinel-2-l2a`), dynamically reads `proj:transform`, harmonizes ESA Processing Baseline $\ge 04.00$ (`-0.1` offset), applies pixel-level `SCL` masking, computes 2-scene median composites for Pre-Monsoon (MAM) and Post-Monsoon (OND) 2016–2026 (22 seasonal records), and clips strictly to the OSM twin basins (`+10 m` buffer) and a `250 m` riparian ring (`NDVI`, `NDBI`).
4. **Cross-Sensor & Meteorological Expansion:** Retrieves **JRC Global Surface Water** (`jrc-gsw`), **Landsat C2 L2** (`landsat-c2-l2`, 2022–2026), and **NASA POWER MERRA-2** `PRECTOTCORR`, `T2M`, `T2M_MAX`, `T2M_MIN`, `RH2M` (all 11 years 2016–2026 measured).
5. **Statistical & ML Upgrades:** Added Hamed & Rao (1998) autocorrelation-modified Mann-Kendall, Seasonal Mann-Kendall (Hirsch et al., 1982), Pettitt (1979) change-point test, fixed the `rainfall_correlation.py` sign bug (`abs(pearson_r)`), added multivariate climate OLS regression, and ran non-circular temporal-holdout RF evaluation plus real Moti Jheel RGB `YOLOv8s-Seg` inference (`evaluate_ml_models.py`).

---

## 2. Capability Matrix (Current Verified State)

| Capability | Status | Evidence / File Reference |
| :--- | :--- | :--- |
| Centralized YAML config (`config.yaml`) | `IMPLEMENTED AND VERIFIED` | `config.yaml`, `jaldrishti/config.py` |
| OSM Twin-Reservoir GeoJSON & GPX (`33099232`, `33099233`) | `IMPLEMENTED AND VERIFIED` | `fetch_lake_boundary_osm.py`, `data/ground_truth/moti_jheel_osm_boundary.geojson` |
| Sentinel-2 L2A PB>=04.00 harmonization + `SCL` masking | `IMPLEMENTED AND VERIFIED` | `jaldrishti/preprocessing/spectral_indices.py`, `cloud_mask.py`, `fetch_real_water_areas.py` |
| Polygon-clipped `NDWI`, `MNDWI`, `AWEI_sh`, `NDVI`, `NDBI` | `IMPLEMENTED AND VERIFIED` | `fetch_real_water_areas.py`, `data/raw/moti_jheel_real_areas.csv` |
| JRC GSW & Landsat C2 L2 cross-sensor validation | `IMPLEMENTED AND VERIFIED` | `fetch_real_water_areas.py`, `data/processed/cross_sensor_validation.json` |
| NASA POWER `PRECTOTCORR`, `T2M`, `RH2M` (2016–2026) | `IMPLEMENTED AND VERIFIED` | `fetch_real_rainfall.py`, `data/raw/kanpur_real_monsoon_rainfall.csv` |
| Original, Hamed-Rao Modified & Seasonal Mann-Kendall | `IMPLEMENTED AND VERIFIED` | `jaldrishti/statistics/mann_kendall.py` |
| Sen's Slope & Pettitt (1979) Change-Point Test | `IMPLEMENTED AND VERIFIED` | `jaldrishti/statistics/sens_slope.py`, `change_point.py` |
| Climate correlation & multivariate OLS regression | `IMPLEMENTED AND VERIFIED` | `jaldrishti/statistics/rainfall_correlation.py` |
| Basin-bounded OLS projections with 95% CIs | `IMPLEMENTED BUT UNVALIDATED` | `jaldrishti/statistics/future_projections.py` |
| Multi-Spectral Random Forest (non-circular 6-band holdout) | `IMPLEMENTED BUT UNVALIDATED` (proxy labels, no field DGPS) | `evaluate_ml_models.py`, `outputs/reports/ML_EVALUATION.json` |
| YOLOv8s-Seg inference on Moti Jheel RGB | `IMPLEMENTED AND VERIFIED` (low recall `0.279` on 10m RGB) | `evaluate_ml_models.py`, `models/jaldrishti_90plus_precision_model.pt` |
| Field DGPS perimeter survey & bathymetry | `NOT FOUND` (physical fieldwork required) | Explicitly noted as missing in reports |
| Verified community IKS survey transcripts | `NOT FOUND` (`iks_interviews.csv` is template only) | `jaldrishti/community_iks/interview_analyzer.py` flags `verified_field_data: false` |
| Automated unit & integration tests (`pytest`) | `IMPLEMENTED AND VERIFIED` (24/24 pass) | `tests/test_*.py` |

---

## 3. Environment & Verification Summary

- **Python / Dependency Alignment (`requirements.txt`, `setup_env.sh`):** Updated to pin `numpy>=1.26.4,<2.0.0` (resolving `torch 2.2.2` C-API compatibility on macOS `x86_64`), include `pystac-client`, `planetary-computer`, `tifffile`, `fsspec`, `zarr`, `aiohttp`, `reportlab`, `fpdf2`, `pypdf`, `pytest`, and remove unused GEE references.
- **Test Execution (`./venv/bin/pytest tests/ -v`):** **24 passed in 2.65s** across `test_extended_pipeline.py` (13 tests), `test_ground_truth.py` (3 tests), `test_spectral_indices.py` (4 tests), and `test_statistics.py` (4 tests).

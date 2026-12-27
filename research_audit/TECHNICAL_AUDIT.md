# JalDrishti — Production Technical Audit (`TECHNICAL_AUDIT.md`)

**Audit Target:** `/Users/anika/Downloads/Utkarsh/NCSC` (JalDrishti v2.1.0, Final Production Upgrade State)  
**Audit Standard:** Code-verified, runtime-tested audit across all modules, acquisition inventories, validation layers, provenance manifests, and test suites (`Modules A–M`, `T1–T10`).

---

## 1. Executive Summary of Production Architecture

JalDrishti has been engineered into a clean-run, cryptographically manifested, multi-sensor remote-sensing and statistical research pipeline monitoring **Moti Jheel, Kanpur Nagar, Uttar Pradesh, India** (`26.4761°N, 80.3141°E`; UTM Zone 44N / `EPSG:32644`).

Key architecture and engineering milestones verified in this state:
1. **Repository Hygiene & Quarantine (`Module A`):** Legacy NCSC wrapper scripts (`jaldrishti_complete_run.py`, `generate_results_hub.py`, `fetch_all_real_data_and_run.py`, `community_iks/`, `prevention_and_precaution_engine.py`, `societal_report_generator.py`, legacy `outputs/charts/3_future_extinction_forecast.png`) were quarantined to `archive/legacy_ncsc/`. A pinned `requirements.lock.txt`, unified `config.yaml` (`jaldrishti/config.py`), structured logger/hasher (`jaldrishti/provenance.py`), and single-command orchestrator (`run_pipeline.py`) now govern all execution.
2. **Spatial Integrity (`Module B`, `jaldrishti/spatial.py`):** OpenStreetMap twin-reservoir polygons (`way 33099232` South `26,527.62 m²`, `way 33099233` North `27,893.33 m²`, combined `54,420.95 m²`) are validated for metric UTM projection (`EPSG:32644`), polygon validity, zero compartment overlap (`0.0 m²`), and strict disjointness between `shoreline_buffer_10m` (`710 px`) and `riparian_ring_250m` (`5,133 px`) using pixel-center-in-polygon selection.
3. **Harmonized Sentinel-2 L2A Acquisition & Inventory (`Modules C–D`):** `418` Planetary Computer STAC candidates are logged in `data/interim/sentinel2_acquisition_inventory.json`; `44` distinct-date clear scenes (`2` per MAM/OND seasonal composite for `2016–2026`, `aoi_clear_fraction = 1.0`) undergo ESA PB `>= 04.00` `-0.1` offset harmonization, `SCL` masking (`[0, 1, 3, 8, 9, 10, 11]`), `AWEI_sh` / `MNDWI` / `NDWI` extraction, shoreline mixed-pixel RSS/bound uncertainty, and `[-0.10, +0.10]` threshold sensitivity analysis.
4. **Independent Validation & Cross-Sensor Corroboration (`Modules E, F, I, J`):** `evaluate_ml_models.py` resolves circular RF–AWEI discrepancy via out-of-sample ESA WorldCover retraining (`2020 -> 2021`), benchmarks optical indices & RF against IO Annual LULC (`2017–2023`) and Sentinel-1 C-band SAR RTC (`2016–2026`), demotes `YOLOv8s-Seg` (`Recall = 0.2837, IoU = 0.275`) to exploratory status, and exports an unbiased `n = 300` stratified sampling protocol (`data/validation/stratified_reference_protocol.csv`). Landsat `2022–2026` explicitly excludes SLC-off Landsat-7 (`LE07`).
5. **Statistical Rigor & Claim Discipline (`Modules G, H, K, L`):** `run_real_data_analysis.py` computes original MK, Hamed-Rao with small-sample deflation safeguard (`p_value_conservative`), Seasonal MK, Sen's slope with Gilbert (1987) 95% CIs, Pettitt (1979) change-point, Holm-Bonferroni FWER adjustments, multi-window NASA POWER antecedent rainfall correlations (`JJAS`, `JAS`, `ON`, `HydroYr`), and OLS regression with VIF/Durbin-Watson/Shapiro-Wilk diagnostics. Future forecasts (`2027–2035`) and unverified capacity/causal/IKS claims are removed from primary outputs.
6. **Testing & Provenance (`Module M`, `T1–T10`):** **32/32 `pytest` tests** pass, and `outputs/manifests/run_manifest.json` + `input_checksums.sha256` track every run.

---

## 2. Capability Classification Matrix

| Capability | Classification | Evidence / File Reference |
| :--- | :--- | :--- |
| Centralized YAML config + dependency lock (`requirements.lock.txt`) | `IMPLEMENTED AND VERIFIED` | `config.yaml`, `jaldrishti/config.py`, `requirements.lock.txt` |
| Provenance manifest, git state & SHA-256 checksums (`run_pipeline.py`) | `IMPLEMENTED AND VERIFIED` | `jaldrishti/provenance.py`, `outputs/manifests/run_manifest.json` |
| OSM twin-reservoir UTM geometry & disjoint mask topology | `IMPLEMENTED AND VERIFIED` | `jaldrishti/spatial.py`, `fetch_lake_boundary_osm.py` |
| Sentinel-2 PB `>= 04.00` harmonization, `SCL` masking, 418-scene inventory | `IMPLEMENTED AND VERIFIED` | `fetch_real_water_areas.py`, `data/interim/sentinel2_acquisition_inventory.json` |
| Polygon-clipped `AWEI_sh` + uncertainty + threshold sensitivity | `IMPLEMENTED AND VERIFIED` | `data/raw/moti_jheel_real_areas.csv`, `REAL_DATA_ANALYSIS.json` |
| JRC GSW, ESA WorldCover, IO Annual LULC, L8/9 C2 L2, S1 SAR RTC | `IMPLEMENTED AND VERIFIED` | `data/processed/independent_reference_layers.npz`, `cross_sensor_validation.json` |
| NASA POWER `PRECTOTCORR`, `T2M`, `RH2M` + antecedent windows (`2015–2026`) | `IMPLEMENTED AND VERIFIED` | `fetch_real_rainfall.py`, `data/raw/kanpur_real_monsoon_rainfall.csv` |
| MK, Hamed-Rao (deflation safeguard), Seasonal MK, Sen CI, Pettitt, Holm | `IMPLEMENTED AND VERIFIED` | `jaldrishti/statistics/*.py`, `outputs/tables/*` |
| RF–AWEI discrepancy audit & WorldCover-trained non-circular RF | `IMPLEMENTED BUT UNVALIDATED` (EO proxy, no field GPS) | `evaluate_ml_models.py`, `outputs/reports/ML_AND_VALIDATION_AUDIT.json` |
| Exploratory `YOLOv8s-Seg` audit (demoted from primary study) | `IMPLEMENTED AND VERIFIED` (low recall `0.2837` on 10 m RGB) | `models/jaldrishti_90plus_precision_model.pt`, `ML_AND_VALIDATION_AUDIT.json` |
| Stratified `n = 300` blind validation sampling protocol | `PARTIALLY IMPLEMENTED` (coordinates ready; analyst labels pending) | `data/validation/stratified_reference_protocol.{csv,geojson}` |
| Physical field DGPS walk, bathymetry & water quality assays | `NOT FOUND` (physical fieldwork required) | Documented in `LIM-01` (`limitations_register.json`) |
| Automated test suite (`T1–T10`) | `IMPLEMENTED AND VERIFIED` (`32/32 passed`) | `tests/test_*.py` |

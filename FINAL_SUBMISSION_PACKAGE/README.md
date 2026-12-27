# JALDRISHTI (जल-दृष्टि — "Water Vision")
### Multi-Spectral Satellite, Meteorological & Non-Parametric Statistical Monitoring of Moti Jheel, Kanpur

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python: 3.11](https://img.shields.io/badge/Python-3.11-brightgreen.svg)]()

---

## 1. Executive Summary

**JalDrishti** is an open-source environmental remote-sensing and statistical analysis pipeline investigating surface-water dynamics and surrounding urban land-cover pressures at **Moti Jheel, Kanpur, Uttar Pradesh, India** ($26.4761^\circ\text{N}, 80.3141^\circ\text{E}$; UTM Zone 44N / `EPSG:32644`) across **2016–2026**.

The production pipeline implements:
1. **Authoritative Polygon-Clipped Water Extraction (`fetch_real_water_areas.py`)**:
   - Retrieves **ESA Copernicus Sentinel-2 Level-2A** Bottom-of-Atmosphere (BOA) bands (`B02`, `B03`, `B04`, `B08`, `B11`, `B12`, `SCL`) via **Microsoft Planetary Computer STAC**.
   - Harmonizes ESA Processing Baseline $\ge 04.00$ (`-0.1` reflectance offset) with earlier baselines (`02.xx`), applies pixel-level `SCL` cloud/shadow/nodata masking, and builds **multi-scene seasonal median composites** for **Pre-Monsoon (MAM)** and **Post-Monsoon (OND)** across 2016–2026.
   - Clips strictly to the **OpenStreetMap twin-reservoir polygons** (`way 33099232` South compartment, `way 33099233` North compartment; combined `54,420.9 m²`) plus a `10 m` shoreline buffer, and tracks `NDVI` / `NDBI` in a `250 m` riparian buffer ring.
   - Evaluates **NDWI** (McFeeters, 1996), **MNDWI** (Xu, 2006), and shadow-eliminated **AWEI_sh** (Feyisa et al., 2014).
2. **Cross-Sensor & Reference Validation**:
   - Compares Sentinel-2 measurements against **JRC Global Surface Water (`jrc-gsw`)** and **USGS Landsat Collection 2 Level-2 (`landsat-c2-l2`)** post-monsoon scenes.
3. **Meteorological Coupling (`fetch_real_rainfall.py`)**:
   - Fetches **NASA POWER MERRA-2** monthly precipitation (`PRECTOTCORR`), 2 m air temperature (`T2M`), and relative humidity (`RH2M`) for 2016–2026.
4. **Non-Parametric Trend, Change-Point & Multivariate Statistics (`jaldrishti/statistics/`)**:
   - Original & **Hamed-Rao (1998) autocorrelation-modified Mann-Kendall**, **Seasonal Mann-Kendall** (Hirsch et al., 1982), **Sen's slope estimator**, **Pettitt (1979) change-point detection**, Pearson/Spearman climate coupling, multiple OLS climate regression, and basin-bounded trajectory modeling.
5. **Machine Learning Evaluation (`evaluate_ml_models.py`)**:
   - Temporal holdout evaluation (Train: 2016–2021, Test: 2022–2026) of `MultiSpectralRandomForest` (11 features) and real-world Moti Jheel RGB inference evaluation of `YOLOv8s-Seg`.

---

## 2. Repository Structure

```
NCSC/
├── config.yaml                          # Centralized site, STAC, index, ML & statistical config
├── requirements.txt                     # Verified Python dependencies
├── setup_env.sh                         # Virtual environment & test verification script
├── fetch_lake_boundary_osm.py           # Overpass API twin-reservoir boundary (GeoJSON + GPX)
├── fetch_real_rainfall.py               # NASA POWER MERRA-2 meteorology fetcher
├── fetch_real_water_areas.py            # Polygon-clipped Sentinel-2 + JRC GSW + Landsat pipeline
├── evaluate_ml_models.py                # Random Forest & YOLOv8s-Seg empirical benchmark
├── run_real_data_analysis.py            # Statistical, change-point & reporting pipeline
├── generate_scientific_charts.py        # 300 DPI publication-grade figures
├── jaldrishti_complete_run.py           # Submission package PDF & figure compiler
├── generate_results_hub.py              # Master RESULTS/ hub compiler
├── fetch_all_real_data_and_run.py       # End-to-end orchestrator
│
├── jaldrishti/                          # Core Python Package
│   ├── config.py                        # Typed YAML config dataclasses
│   ├── preprocessing/                   # Radiometric harmonization, SCL/QA60 masks, spectral indices
│   ├── models/                          # NDWI baseline, Random Forest, YOLOv8 evaluation
│   ├── statistics/                      # Mann-Kendall, Hamed-Rao, Seasonal MK, Pettitt, Sen, OLS
│   ├── validation/                      # UTM polygon geometry & multi-model comparison (IoU, Kappa)
│   ├── community_iks/                   # Qualitative survey parser (awaiting primary field data)
│   └── reporting/                       # Data-driven diagnostic & dossier generators
│
├── data/
│   ├── ground_truth/                    # OSM GeoJSON & dual-track GPX vector boundary
│   ├── raw/                             # Seasonal Sentinel-2 & NASA POWER CSV/JSON tables
│   ├── processed/                       # Cached .npz band composites & cross-sensor validation JSON
│   ├── ndwi_masks/                      # Diagnostic RGB + water-mask PNGs
│   └── interviews/                      # Template survey placeholders (excluded from claims)
│
├── models/
│   └── jaldrishti_90plus_precision_model.pt  # Colab-trained YOLOv8s-Seg checkpoint
├── outputs/                             # Verified JSON reports, Markdown dossiers & PNG charts
└── tests/                               # 24 automated pytest/unittest verification tests
```

---

## 3. Quickstart & Reproduction

```bash
# 1. Setup environment and run tests
./setup_env.sh

# 2. Run offline analysis + ML evaluation + chart compilation from cached real composites
./venv/bin/python evaluate_ml_models.py
./venv/bin/python run_real_data_analysis.py
./venv/bin/python generate_scientific_charts.py

# 3. Re-fetch all remote satellite/meteorology data and execute full pipeline
./venv/bin/python fetch_all_real_data_and_run.py
```

---

## 4. Scientific Integrity & Limitations
- OpenStreetMap vectors (`ways 33099232, 33099233`) serve as the spatial basin mask; no physical field DGPS walk or bathymetry has been conducted.
- Community interview files in `data/interviews/` are template placeholders and are excluded from empirical claims.
- `YOLOv8s-Seg` weights (`models/jaldrishti_90plus_precision_model.pt`) were trained externally in Google Colab on single-class `water_body` tiles and are evaluated explicitly against multi-spectral `AWEI_sh` on Moti Jheel RGB crops.

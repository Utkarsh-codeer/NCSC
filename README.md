# JALDRISHTI (जल-दृष्टि)
### Multi-Sensor Remote Sensing, Meteorological Attribution & Non-Parametric Statistical Audit of Moti Jheel, Kanpur (2016–2026)

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python: 3.11.3](https://img.shields.io/badge/Python-3.11.3-blue.svg)]()
[![Tests: 32 Passed](https://img.shields.io/badge/Tests-32%2F32%20Passed-brightgreen.svg)]()

---

## 1. Executive Summary

**JalDrishti** is a reproducible geospatial and statistical research pipeline investigating decadal (`2016–2026`) surface-water dynamics at **Moti Jheel**, a twin-compartment urban artificial reservoir in Kanpur Nagar, Uttar Pradesh, India (`26.4761°N, 80.3141°E`; UTM Zone 44N / `EPSG:32644`).

Rather than unclipped bounding-box heuristics or unvalidated machine-learning forecasts, the production pipeline couples:
1. **Validated Twin-Basin Spatial Masking (`jaldrishti/spatial.py`)**: Strict `EPSG:32644` metric masks built from OpenStreetMap polygons (`way 33099232` South compartment: `26,527.62 m²`, `266` 10 m px; `way 33099233` North compartment: `27,893.33 m²`, `283` 10 m px; union `54,420.95 m²` / `549` px), surrounded by a disjoint `10 m` shoreline transition buffer (`710` px union with basin) and a strictly non-overlapping `250 m` urban riparian ring (`5,133` px).
2. **Harmonized Sentinel-2 L2A Time Series (`fetch_real_water_areas.py`)**: `418` Microsoft Planetary Computer STAC candidates audited across Pre-Monsoon (`MAM`) and Post-Monsoon (`OND`) windows (`2016–2026`), deduplicated to `44` distinct-date scenes (`n = 2` clear scenes per seasonal slot, `aoi_clear_fraction = 1.0`), ESA Processing Baseline `>= 04.00` (`-0.1` reflectance offset) harmonized, `SCL` masked, and evaluated primarily via `AWEI_sh > 0.0` with boundary mixed-pixel RSS/bound uncertainty and `[−0.10, +0.10]` threshold sensitivity.
3. **Multi-Sensor Cross-Corroboration (`cross_sensor_validation.json`)**: Independent comparison against **JRC Global Surface Water v1.3 (`1984–2020`)**, **ESA WorldCover 10 m (`2020–2021`)**, **Impact Observatory / Esri Annual LULC 10 m (`2017–2023`)**, **USGS Landsat 8/9 Collection 2 L2 (`2022–2026`, excluding SLC-off `LE07`)**, and **Sentinel-1 C-band SAR RTC (`2016–2026`)**.
4. **Non-Parametric Trend, Step-Change & Climate Attribution (`run_real_data_analysis.py`)**: Original Mann-Kendall, Hamed-Rao (1998) modified Mann-Kendall with small-sample deflation safeguard, Seasonal Mann-Kendall, Sen's slope with Gilbert (1987) 95% CIs, Pettitt (1979) change-point detection, Holm-Bonferroni FWER adjustment, NASA POWER MERRA-2 antecedent precipitation windows (`JJAS`, `JAS`, `ON`, `HydroYear`), and multivariate OLS regression with VIF/Durbin-Watson/Shapiro-Wilk diagnostics.
5. **Independent ML Resolution & Exploratory CV Audit (`evaluate_ml_models.py`)**: Resolves prior RF–AWEI circularity by retraining Random Forest on ESA WorldCover `2020` and testing on held-out `2021`, while demoting external Colab-trained `YOLOv8s-Seg` (`Recall = 0.2837`, `IoU = 0.275`, 0 detections in 8/11 years) to exploratory status.

---

## 2. Headline Verified Findings (`2016–2026`)

- **Step-Change Hydrological Expansion (2022):** Post-monsoon `AWEI_sh` (`buf10`) shifted significantly at **2022** (Pettitt `K = 30.0`, `p = 0.0485`), increasing mean surface-water extent by **`+94.5%`** from `23,383.3 m²` (`2016–2021`) to `45,480.0 m²` (`2022–2026`, peaking at `47,800 ± 570 m²` in 2024 and `44,000 ± 561 m²` in 2026).
- **Twin-Compartment Asymmetry:** While the North compartment (`way 33099233`) persisted (`12,000–24,100 m²` optical, significant monotonic trend `Z = +3.133, Holm p = 0.01038`), the South compartment (`way 33099232`) held `0 m²` optical open water during `2019–2021` post-monsoon (`0–2,200 m²` in Sentinel-1 SAR `VV < -16 dB`) before refilling sharply in late 2022 (`18,100 m²` in OND 2022; `22,700–23,300 m²` in 2023–2025; `12,500 m²` S1 SAR in 2022).
- **Seasonal & Threshold Robustness:** Seasonal Mann-Kendall across all 22 pre/post composites is strongly positive (`Z = +3.358, p = 0.000785`, Seasonal Sen `= +2,841.3 m²/yr`). Across all 8 threshold/mask/index sensitivity variants (`AWEI_sh` `-0.10` to `+0.10`, unbuffered basin, `MNDWI`, `NDWI`), Sen's slope stays within `+2,800` to `+3,175 m²/yr` and Pettitt break stays in `2021–2022` (`p = 0.0485`).
- **Climate Non-Causality:** No precipitation window (`JJAS r = -0.074`, `JAS r = -0.025`, `ON r = +0.189`, `HydroYear r = -0.006`) or multivariate OLS model (`R² = 0.390`, Adjusted `R² = -0.017`, `F p = 0.493`) explains the 2022 water-area shift statistically (`p > 0.20`). Causal attribution requires verified municipal operational/engineering records not available in satellite archives.

---

## 3. Repository Architecture

```
NCSC/
├── config.yaml                          # Centralized study configuration (SHA-256 recorded per run)
├── requirements.txt                     # Minimum compatible dependencies
├── requirements.lock.txt                # Exact pip-freeze environment lock (Python 3.11.3)
├── run_pipeline.py                      # Single-command reproducible orchestrator & provenance logger
├── fetch_lake_boundary_osm.py           # Overpass API vector boundary + UTM 44N validation
├── fetch_real_rainfall.py               # NASA POWER MERRA-2 daily meteorology & seasonal windows
├── fetch_real_water_areas.py            # Sentinel-2 L2A + JRC + WorldCover + IO-LULC + Landsat + S1 SAR
├── evaluate_ml_models.py                # RF-AWEI resolution, WorldCover/IO/S1 metrics, YOLO audit
├── run_real_data_analysis.py            # MK, Hamed-Rao, Seasonal MK, Sen CI, Pettitt, Holm, OLS, tables
├── generate_scientific_charts.py        # 8 publication-grade figures (300 DPI PNG + vector PDF)
├── jaldrishti/                          # Core modular package
│   ├── config.py                        # Typed configuration dataclasses
│   ├── spatial.py                       # EPSG:32644 validation, topological checks, grid masks
│   ├── provenance.py                    # Structured logging, git state, SHA-256 manifest builder
│   ├── preprocessing/                   # PB>=04.00 harmonization, SCL/QA60 masks, spectral indices
│   ├── models/                          # NDWI/AWEI baseline, 6-band Random Forest, YOLOv8 evaluator
│   ├── statistics/                      # Mann-Kendall, Hamed-Rao, Seasonal MK, Sen CI, Pettitt, OLS
│   ├── validation/                      # Independent validation protocol & cross-product comparisons
│   └── reporting/                       # Structured report helpers (legacy prediction tools excluded)
├── data/
│   ├── ground_truth/                    # OSM GeoJSON, GPX, and metadata JSON
│   ├── interim/                         # Sentinel-2 scene-level acquisition inventory (418 candidates)
│   ├── raw/                             # Read-only cached remote tables (rainfall & area series)
│   ├── processed/                       # Band composite cubes & multi-sensor reference layers (.npz/.json)
│   └── validation/                      # Stratified 300-point validation protocol (unlabeled human schema)
├── outputs/
│   ├── figures/                         # fig01..fig08 (.png + .pdf)
│   ├── tables/                          # table1, table2 (.csv) and PUBLICATION_TABLES.md
│   ├── reports/                         # REAL_DATA_ANALYSIS.json, ML_AND_VALIDATION_AUDIT.json, limitations_register.json
│   └── manifests/                       # run_manifest.json and input_checksums.sha256
├── docs/                                # Peer-review technical documentation suite (Module M)
├── research_audit/                      # Technical & research-readiness audit suite
├── tests/                               # 32 automated tests covering T1-T10
└── archive/legacy_ncsc/                 # Quarantined NCSC competition scripts & legacy forecast plots
```

---

## 4. Quickstart & Reproduction

```bash
# 1. Offline clean reproduction from checksummed raw/processed data (~40 s)
./venv/bin/python run_pipeline.py --clean --skip-fetch

# 2. Full end-to-end clean reproduction including live STAC & NASA POWER re-fetch
./venv/bin/python run_pipeline.py --clean

# 3. Run the 32-test QA suite independently
./venv/bin/pytest tests/ -v
```

---

## 5. Module M Documentation Index

- [Methodology](file:///Users/anika/Downloads/Utkarsh/NCSC/docs/METHODOLOGY.md) — Spatial geometry, Sentinel-2 harmonization, spectral physics, cross-sensor comparison, and ML design.
- [Statistical Methods](file:///Users/anika/Downloads/Utkarsh/NCSC/docs/STATISTICAL_METHODS.md) — Exact formulas, assumptions, autocorrelation safeguards, Holm-Bonferroni FWER, and OLS diagnostics.
- [Data Dictionary](file:///Users/anika/Downloads/Utkarsh/NCSC/docs/DATA_DICTIONARY.md) — Complete schema for every CSV, GeoJSON, NPZ, JSON, and table column.
- [Data Provenance & Licenses](file:///Users/anika/Downloads/Utkarsh/NCSC/docs/DATA_PROVENANCE.md) — Upstream sensors, ODbL / CC-BY attribution, redistribution rules, and SHA-256 digests.
- [Validation Protocol](file:///Users/anika/Downloads/Utkarsh/NCSC/docs/VALIDATION_PROTOCOL.md) — RF–AWEI resolution, cross-product agreement, and 300-point blind photo-interpretation protocol.
- [Limitations Register](file:///Users/anika/Downloads/Utkarsh/NCSC/docs/LIMITATIONS.md) — Critical validation gaps, resolution limits, and explicit non-causal / excluded-claim boundaries.
- [Reproducibility Guide](file:///Users/anika/Downloads/Utkarsh/NCSC/docs/REPRODUCIBILITY.md) — Locked dependencies, hardware/OS notes, and command verification.

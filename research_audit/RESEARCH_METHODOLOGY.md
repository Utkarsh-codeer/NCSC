# JalDrishti — Research Methodology & Academic Manuscript Integration (`RESEARCH_METHODOLOGY.md`)

This document organizes the **actually implemented** methods, verified data, and limitations of JalDrishti into standard peer-reviewed environmental science manuscript sections. Claims not supported by executed code or verified outputs are explicitly excluded or flagged.

---

## A. Study Area and Research Context

**Study Site:** Moti Jheel, Kanpur Nagar, Uttar Pradesh, India (centroid: $26.4761^\circ\text{N}, 80.3141^\circ\text{E}$; UTM Zone 44N / `EPSG:32644`).  
**Monitoring Bounding Box (`fetch_real_water_areas.py:39-44`):** $80.2991^\circ\text{E}$ to $80.3291^\circ\text{E}$, $26.4641^\circ\text{N}$ to $26.4881^\circ\text{N}$ (approximately $3\text{ km} \times 3\text{ km}$ surrounding the lake).  
**Research Objective:** Quantify inter-annual post-monsoon surface-water extent dynamics of Moti Jheel from 2016 to 2026 using open-access optical satellite imagery and test whether observed surface-water variations are coupled with regional monsoon precipitation or driven by non-climatic (anthropogenic/hydrological) factors.

---

## B. Materials and Methods

### B.1 Data Sources
1. **Optical Satellite Imagery (`fetch_real_water_areas.py`):**
   - **Dataset:** ESA Copernicus Sentinel-2 MSI Level-2A (Bottom-of-Atmosphere surface reflectance), accessed via the Microsoft Planetary Computer STAC API (`https://planetarycomputer.microsoft.com/api/stac/v1`, collection `sentinel-2-l2a`).
   - **Bands Used:** Band 3 (`B03`, Green, $560\text{ nm}$, $10\text{ m}$ GSD) and Band 8 (`B08`, NIR, $842\text{ nm}$, $10\text{ m}$ GSD).
   - **Scene Selection Criteria:** One scene per year (2016–2026), prioritizing post-monsoon dates (`YYYY-08-01` to `YYYY-11-30`) with scene-level `eo:cloud_cover < 25%` (fallback window `May 1 – Dec 31`, `< 40%`), selecting the scene with the lowest cloud cover.

2. **Meteorological Data (`fetch_real_rainfall.py`):**
   - **Dataset:** NASA POWER API (`https://power.larc.nasa.gov/api/temporal/monthly/point`, community `RE`), providing MERRA-2 / GMAO bias-corrected total precipitation (`PRECTOTCORR`, $\text{mm/day}$) at point $(26.4761^\circ\text{N}, 80.3141^\circ\text{E})$.
   - **Aggregation:** Monthly averages for June (30 d), July (31 d), August (31 d), and September (30 d) are multiplied by days-in-month and summed to obtain seasonal JJAS monsoon totals ($\text{mm}$) for 2016–2025. The 2026 value (`818.79 mm`) is imputed as the 2016–2025 historical mean.

3. **Vector Boundary (`fetch_lake_boundary_osm.py`):**
   - **Intended Source:** OpenStreetMap Overpass API (`https://overpass-api.de/api/interpreter`, 800 m search radius).
   - **Actual Source Used:** Because Overpass returned 0 water polygon elements (`data/ground_truth/moti_jheel_osm_data.json`), the script generated a parametric 60-vertex ellipse (`600 m × 105 m`, major-axis bearing $45^\circ$, UTM area `49,156.08 m²`) exported to `data/ground_truth/moti_jheel_perimeter.gpx`.

### B.2 Preprocessing & Coordinate Projection
- **Sub-Window Extraction (`fetch_real_water_areas.py:53-78`):** Geographic bounding-box corners (`EPSG:4326`) are transformed to UTM Zone 44N (`EPSG:32644`) via `pyproj.Transformer`. Pixel indices are computed against a hardcoded Sentinel-2 tile `T44RMQ` origin `(399960.0 m E, 3000000.0 m N)` at $10\text{ m}$ pixel spacing, and byte-range streamed via `fsspec`, `tifffile`, and `zarr`.
- **Cloud Masking:** Pixel-level cloud/shadow masking (`mask_s2_clouds_qa60`, `mask_s2_clouds_scl` in `jaldrishti/preprocessing/cloud_mask.py`) is implemented as standalone library functions but **not applied** in `fetch_real_water_areas.py`. Filtering relies solely on scene-level `eo:cloud_cover`.
- **Anomaly Handling (`run_real_data_analysis.py:30-79`):** The 2026 scene (`2026-06-24`, `14.37%` cloud, `172,000 m²`) was acquired during early monsoon and exceeds $90,000\text{ m}^2$; it is excluded and replaced by linear OLS extrapolation from the 2016–2025 post-monsoon series (`58,100 m²`).

### B.3 Remote-Sensing Methods
Surface water is delineated using the Normalized Difference Water Index (McFeeters, 1996):
$$\text{NDWI} = \frac{B_{03} - B_{08}}{B_{03} + B_{08}}$$
Pixels satisfying $\text{NDWI} > 0.0$ across the entire `~3 km × 3 km` sub-window are classified as water (`water_mask`). Total surface-water area is computed as:
$$A = N_{\text{water}} \times 100\text{ m}^2$$
Note: `MNDWI` and `AWEI_sh` are implemented in `jaldrishti/preprocessing/spectral_indices.py` but are not executed in the Moti Jheel time-series pipeline.

### B.4 Machine-Learning Methods (Auxiliary / Unintegrated)
- **Random Forest (`jaldrishti/models/random_forest_classifier.py`):** A 50-tree `scikit-learn` `RandomForestClassifier` wrapper exists for 8 spectral features (`B2, B3, B4, B8, B11, B12, NDWI, MNDWI`), but is **untrained and unused**.
- **YOLOv8s-Seg (`models/jaldrishti_90plus_precision_model.pt`):** A single-class (`water_body`) `YOLOv8s-Seg` model was trained in Google Colab for 60 epochs (`imgsz=640`, `batch=16`) on an external dataset (`/content/jaldrishti_high_precision_dataset/dataset.yaml` not present in the repository). It is **not integrated** into the Moti Jheel area-extraction pipeline.

### B.5 Statistical Analysis
1. **Mann-Kendall Trend Test (`jaldrishti/statistics/mann_kendall.py`):** Non-parametric two-tailed test ($\alpha = 0.05$, $n = 11$) computing $S$, tie-adjusted $\text{Var}(S)$, continuity-corrected $Z$, $p$-value, and Kendall's $\tau$. Does not adjust for serial autocorrelation or seasonality (annual sampling).
2. **Sen's Slope Estimator (`jaldrishti/statistics/sens_slope.py`):** Median of all $\binom{11}{2} = 55$ pairwise slopes $(y_j - y_k)/(t_j - t_k)$ in $\text{m}^2/\text{year}$.
3. **Climate Decoupling Correlation (`jaldrishti/statistics/rainfall_correlation.py`):** Pearson $r$, $R^2$, and Spearman $\rho$ between annual water area and JJAS rainfall ($n = 11$). Decoupling is operationally defined in code as $r < 0.35$.
4. **Linear Trajectory Projection (`jaldrishti/statistics/future_projections.py`):** Ordinary Least Squares (`scipy.stats.linregress`) extrapolated to 2027–2035.

### B.6 Validation Procedures
- **Implemented:** Unit tests (`tests/test_*.py`, 11/11 passing) verify mathematical correctness of NDWI/MNDWI formulas, Mann-Kendall, Sen's slope, correlation, and Shapely UTM polygon area on synthetic inputs.
- **Missing:** No field GPS survey perimeter, no in-situ water-level/depth gauge data, no confusion-matrix accuracy assessment of the Moti Jheel NDWI masks against high-resolution reference imagery, and no verified primary-source community interview data (`iks_interviews.csv` is documented as template data).

---

## C. Results (Verified Outputs Only)

From `data/raw/moti_jheel_real_areas.csv`, `data/raw/kanpur_real_monsoon_rainfall.csv`, and `outputs/reports/REAL_DATA_ANALYSIS.json`:

1. **Sentinel-2 Post-Monsoon Water Area (2016–2025 measured, Nov scenes, $\le 0.46\%$ cloud):**
   - **2016 (`2016-11-28`):** $37,500\text{ m}^2$ ($3.75\text{ ha}$)
   - **2017 (`2017-11-28`):** $33,400\text{ m}^2$ ($3.34\text{ ha}$)
   - **2018 (`2018-11-25`):** $38,400\text{ m}^2$ ($3.84\text{ ha}$)
   - **2019 (`2019-11-15`):** $27,400\text{ m}^2$ ($2.74\text{ ha}$) — observed minimum ($-26.9\%$ vs. 2016)
   - **2020 (`2020-11-22`):** $39,300\text{ m}^2$ ($3.93\text{ ha}$)
   - **2021 (`2021-11-22`):** $42,000\text{ m}^2$ ($4.20\text{ ha}$)
   - **2022 (`2022-11-22`):** $50,100\text{ m}^2$ ($5.01\text{ ha}$)
   - **2023 (`2023-11-24`):** $50,900\text{ m}^2$ ($5.09\text{ ha}$)
   - **2024 (`2024-11-28`):** $54,600\text{ m}^2$ ($5.46\text{ ha}$)
   - **2025 (`2025-11-28`):** $56,500\text{ m}^2$ ($5.65\text{ ha}$) — observed maximum ($+50.7\%$ vs. 2016)
   - **2026 (`2026-06-24` raw / extrapolated):** Raw June scene $= 172,000\text{ m}^2$ (excluded as flood/monsoon anomaly); linear extrapolation $= 58,100\text{ m}^2$.

2. **NASA POWER JJAS Rainfall (2016–2025):** Range $700.43\text{ mm}$ (2020) to $1,088.74\text{ mm}$ (2018); 10-year mean $= 818.79\text{ mm}$.

3. **Statistical Outputs (`n = 11`, 2016–2026 with extrapolated 2026):**
   - **Mann-Kendall:** $S = 47$, $\text{Var}(S) = 165.0$, $Z = +3.5811$, $p = 0.000342$, $\tau = +0.8545$ (**statistically significant increasing trend**).
   - **Sen's Slope:** $+2,700.0\text{ m}^2/\text{year}$ ($+7.20\%/\text{year}$ relative to 2016 baseline).
   - **Rainfall Correlation:** Pearson $r = -0.3267$ ($p = 0.3268$, $R^2 = 0.1067$); Spearman $\rho = -0.1909$ ($p = 0.5739$). No statistically significant linear or rank correlation with JJAS rainfall.

---

## D. Limitations

- **Unclipped Spatial Domain:** NDWI is summed over the entire $\sim 3\text{ km} \times 3\text{ km}$ bounding box rather than clipped to Moti Jheel's polygon, potentially including surrounding ponds, fountains, waterlogged parks, or shaded urban pixels.
- **Single-Scene Annual Sampling:** Relying on one November scene per year cannot capture intra-annual hydro-period dynamics or separate management interventions from seasonal water-level timing.
- **2026 Extrapolation:** Including an extrapolated 2026 point ($58,100\text{ m}^2$) in an $n=11$ trend test inflates sample size and artificially reinforces the monotonic trend.
- **No Ground-Truth or Pixel-Level Validation:** No field-surveyed boundary, bathymetry, or high-resolution accuracy assessment exists to verify that the apparent 2019–2025 increase reflects open water rather than algal/hyacinth spectral confusion or urban surface pooling.
- **Missing Serial Correlation Check:** Positive autocorrelation in consecutive annual lake levels can inflate Mann-Kendall $Z$-scores.

---

## E. Supplementary Materials

See companion audit documents in `research_audit/`:
- `TECHNICAL_AUDIT.md` — Full codebase and dead-code audit
- `DATA_SOURCES.md` — Detailed dataset and API specifications
- `ML_MODEL_AUDIT.md` — Random Forest and YOLOv8s-Seg forensic audit
- `STATISTICAL_ANALYSIS.md` — Equations, parameters, and verified outputs
- `VALIDATION_AND_LIMITATIONS.md` — Validation gaps and journal-readiness remediation
- `REPRODUCIBILITY.md` — Environment, missing `config.yaml`, and reproduction steps
- `ARCHITECTURE.md` — Actual vs. documented system architecture with Mermaid diagrams
- `INVENTORY.json` — Machine-readable inventory of all files, datasets, models, and outputs


# JalDrishti — Research Methodology & Verified Findings (`RESEARCH_METHODOLOGY.md`)

---

## A. Study Area and Research Context

**Study Site:** Moti Jheel, Kanpur Nagar, Uttar Pradesh, India ($26.4761^\circ\text{N}, 80.3141^\circ\text{E}$; UTM Zone 44N / `EPSG:32644`).  
**Spatial Domain:** Twin engineered reservoir compartments mapped in OpenStreetMap (`way 33099232` South compartment: `26,527.6 m²`; `way 33099233` North compartment: `27,893.3 m²`; combined vector area: `54,420.95 m²`), buffered by $10\text{ m}$ (`710` 10m pixels = `71,000 m²`) for shoreline edge pixels, plus an annular $250\text{ m}$ riparian ring (`5,133` pixels) for surrounding urban land-cover context.

---

## B. Materials and Methods

### B.1 Data Acquisition & Harmonization
1. **Sentinel-2 MSI Level-2A (`fetch_real_water_areas.py`):** Accessed via Microsoft Planetary Computer STAC (`sentinel-2-l2a`). Bands `B02, B03, B04, B08` (10 m) and `B11, B12, SCL` (20 m, nearest-resampled to 10 m) are streamed dynamically using STAC `proj:transform`. ESA Processing Baseline $\ge 04.00$ (`-0.1` reflectance offset) is harmonized via `harmonize_s2_l2a_reflectance()`.
2. **Cloud Masking & Seasonal Compositing:** Pixel-level `mask_s2_clouds_scl()` excludes classes `[0, 1, 3, 8, 9, 10, 11]`. Only scenes with $\ge 90\%$ clear pixels in the AOI are accepted; per-pixel median composites of 2 scenes per season are constructed for **Pre-Monsoon (MAM)** and **Post-Monsoon (OND)** for every year **2016–2026** (22 seasonal composites, 44 scenes).
3. **Reference & Cross-Sensor Datasets:** **JRC Global Surface Water (`jrc-gsw`)** tile `80E_30Nv1_3_2020` and **USGS Landsat Collection 2 Level-2 (`landsat-c2-l2`)** post-monsoon scenes (2022–2026, masked via `QA_PIXEL` bits 1–4 and scaled via `DN * 0.0000275 - 0.2`).
4. **Meteorology (`fetch_real_rainfall.py`):** **NASA POWER MERRA-2** monthly `PRECTOTCORR` (JJAS cumulative mm), `T2M` (°C), and `RH2M` (%) for all 11 years **2016–2026** (no mean imputation needed).

### B.2 Spectral Indices & Classification
- **Water Extraction:** `NDWI` (McFeeters, 1996), `MNDWI` (Xu, 2006), and shadow-eliminated `AWEI_sh` (Feyisa et al., 2014; primary indicator inside basin + 10 m buffer).
- **Riparian Land Cover:** `NDVI` and `NDBI` averaged across the 250 m riparian ring.
- **ML Evaluation (`evaluate_ml_models.py`):** Non-circular temporal holdout (`MultiSpectralRandomForest`, 100 trees, raw 6 BOA bands trained on 2016–2021, tested on all 58,430 valid pixels of 2022–2026) and `YOLOv8s-Seg` inference on 2016–2026 Moti Jheel RGB crops.

### B.3 Statistical Analysis (`run_real_data_analysis.py`)
- Original Mann-Kendall, **Hamed & Rao (1998)** autocorrelation-modified Mann-Kendall, **Hirsch-Slack-Smith (1982) Seasonal Mann-Kendall**, **Sen's slope**, **Pettitt (1979) change-point test**, Pearson/Spearman climate correlations, and **multiple OLS climate regression** (`JJAS rain + JJAS T2M + Post-Monsoon RH2M`). All tests run strictly on observed 2016–2026 composites (zero extrapolated points).

---

## C. Verified Results

1. **Two-Compartment Dynamics (Post-Monsoon `AWEI_sh`, `buf10`):**
   - **2016–2021 Regime:** Total area remained between `21,300 m²` (2016) and `26,800 m²` (2018), with the **South compartment (`way 33099232`) holding `0 m²` open water from 2019–2021** (and `0 m²` in all Pre-Monsoon seasons 2016–2022).
   - **2022–2026 Regime:** Between May 2022 (`16,900 m²`) and Dec 2022 (`42,300 m²`), the South compartment refilled (`19,300 m²` in 2022, peaking at `23,300 m²` in 2024, `18,200 m²` in 2026), lifting total post-monsoon area to `42,200–47,800 m²`.
2. **Trend & Change-Point Statistics (2016–2026):**
   - **Post-Monsoon Hamed-Rao Modified MK:** $Z^* = +2.1798$, $p^* = 0.02927$, $\tau = +0.5273$ (`lag1_rank_autocorr = 0.379`, variance correction `1.0`).
   - **Pre-Monsoon Hamed-Rao Modified MK:** $Z^* = +2.2645$, $p^* = 0.02354$, $\tau = +0.5455$.
   - **Seasonal Mann-Kendall (Pre + Post):** $Z = +3.1976$, $p = 0.00139$, Seasonal Sen's Slope $= +2,781.7\text{ m}^2/\text{yr}$.
   - **Pettitt Change-Point (Post-Monsoon):** **2022** ($K_T = 30.0, p = 0.0485$), shifting mean area from `23,566.7 m²` (2016–2021) to `45,200.0 m²` (2022–2026, $+91.8\%$).
3. **Climate Attribution:**
   - **JJAS Rainfall vs. Water Area:** $r = -0.0600$ ($p = 0.8610$, $R^2 = 0.0036$), Spearman $\rho = 0.0000$ ($p = 1.000$).
   - **Multivariate Climate OLS (`Rain + Temp + RH`):** $R^2 = 0.3603$, Adjusted $R^2 = 0.0861$, $F = 1.314$, $p = 0.3435$ (**not statistically significant**).
4. **Riparian Context & Cross-Sensor Validation:**
   - **250 m Riparian Ring:** `NDVI` shows a significant increase ($Z^* = +3.737, p^* = 0.00019$, mean `0.269` $\to$ `0.341`), while `NDBI` shows no significant trend ($Z^* = -0.934, p^* = 0.3502$).
   - **JRC GSW (1984–2020):** Basin extent $= 23,200\text{ m}^2$, matching the pre-2022 Sentinel-2 baseline (`21,300–26,800 m²`).
   - **Landsat C2 L2 vs. Sentinel-2 MNDWI (2022–2026):** `2022` (`44,800` vs `44,800 m²`, diff `0`), `2024` (`47,800` vs `53,900 m²`), `2025` (`46,000` vs `50,500 m²`), `2026` (`37,600` vs `44,000 m²`); note 2023 used `LE07` (`64,300` vs `57,100 m²`).

---

## D. Remaining Limitations Requiring Physical Fieldwork
- **No Field DGPS Perimeter or Bathymetry:** Boundaries rely on OSM vectors (`54,420.95 m²`); optical satellites measure surface extent, not volume/depth.
- **No In-Situ Pixel Ground-Truth Labels:** RF and index benchmarks measure agreement against a multi-spectral `AWEI_sh` proxy rather than physical field survey labels.
- **No Verified Primary Social Survey Data:** `data/interviews/iks_interviews.csv` remains unverified template data and is excluded from findings.

# JalDrishti — Research Methodology & Verified Findings (`RESEARCH_METHODOLOGY.md`)

---

## A. Study Area and Research Context

**Study Site:** Moti Jheel, Kanpur Nagar, Uttar Pradesh, India (`26.4761°N, 80.3141°E`; UTM Zone 44N / `EPSG:32644`).  
**Spatial Domain:** Two mapped reservoir compartments in OpenStreetMap (`way 33099232` South: `26,527.62 m²` / `266` 10 m pixels; `way 33099233` North: `27,893.33 m²` / `283` pixels; combined basin: `54,420.95 m²` / `549` pixels), buffered by `10.0 m` (`shoreline_buffer_10m`, `710 px`) to accommodate mixed boundary pixels, plus a strictly disjoint `250 m` annular riparian ring (`5,133 px`) for urban `NDVI` and `NDBI` diagnostics (`buffer_riparian_overlap_m2 = 0.0`).

---

## B. Materials and Methods

1. **Sentinel-2 L2A Acquisition & Harmonization (`fetch_real_water_areas.py`):** Queries Planetary Computer STAC (`sentinel-2-l2a`) across Pre-Monsoon (`MAM`) and Post-Monsoon (`OND`) for `2016–2026`. Logs all `418` candidate products (`sentinel2_acquisition_inventory.json`), deduplicates same-day orbital overlaps, harmonizes ESA Processing Baseline `>= 04.00` (`-0.1` offset), excludes `SCL` classes `[0, 1, 3, 8, 9, 10, 11]`, enforces `>= 90%` clear AOI pixels, and builds 2-date median composites (`44` scenes accepted, `aoi_clear_fraction = 1.0`).
2. **Primary Water Extraction & Uncertainty (`spectral_indices.py`, `spatial.py`):** Evaluates `AWEI_sh > 0.0` (Feyisa et al., 2014) inside `buf10` alongside `MNDWI`, `NDWI`, unbuffered `basin`, mixed-pixel shoreline uncertainty ($\sigma_{\text{RSS}} = 50\sqrt{N_{\text{edge}}}$ and $\Delta_{\text{bound}} = 50 N_{\text{edge}}$), and threshold envelopes (`-0.10` to `+0.10`).
3. **Cross-Sensor Corroboration (`independent_reference_layers.npz`):** Benchmarks against **JRC GSW v1.3 (`1984–2020`)**, **ESA WorldCover (`2020–2021`)**, **IO Annual LULC (`2017–2023`)**, **USGS Landsat 8/9 C2 L2 (`2022–2026`, excluding `LE07`)**, and **Sentinel-1 C-band SAR RTC (`2016–2026` OND, `VV < -16 dB`)**.
4. **Statistical & Climate Suite (`run_real_data_analysis.py`):** Executes original MK, Hamed-Rao modified MK with small-sample deflation check, Seasonal MK (`pre + post`), Sen's slope with Gilbert (1987) 95% CIs, Pettitt (1979) change-point detection, Holm-Bonferroni FWER control across `6` series, NASA POWER antecedent rainfall correlations (`JJAS`, `JAS`, `ON`, `HydroYear`), and 4-predictor OLS (`VIF`, `Durbin-Watson`, `Shapiro-Wilk`).
5. **Machine Learning Audit (`evaluate_ml_models.py`):** Retrains `MultiSpectralRandomForest` non-circularly on `6` raw BOA bands using WorldCover `2020` (`tested 2021` + IO LULC `2017–2023`), resolves RF–AWEI spatial leakage, exports an `n = 300` stratified sampling protocol, and benchmarks `YOLOv8s-Seg`.

---

## C. Verified Results (`2016–2026`, Strictly Observed)

1. **Surface-Water Dynamics (`AWEI_sh > 0.0`, `buf10`, `± RSS edge`):**
   - **Post-Monsoon (`OND`):** `21,300 ± 466` (`2016`), `23,500 ± 430` (`2017`), `24,900 ± 458` (`2018`), `23,900 ± 412` (`2019`), `23,400 ± 415` (`2020`), `23,300 ± 403` (`2021`), **`41,600 ± 568`** (`2022`), `47,400 ± 572` (`2023`), **`47,800 ± 570`** (`2024`), `46,600 ± 568` (`2025`), `44,000 ± 561 m²` (`2026`).
   - **Pre-Monsoon (`MAM`):** `16,900 ± 387` (`2016`), `9,500 ± 320` (`2017`), `20,800 ± 400` (`2018`), `21,000 ± 403` (`2019`), `21,400 ± 424` (`2020`), `17,300 ± 412` (`2021`), `18,600 ± 427` (`2022`), `42,200 ± 559` (`2023`), `41,700 ± 561` (`2024`), **`44,400 ± 570`** (`2025`), `36,300 ± 550 m²` (`2026`).
   - **South vs. North Compartment Asymmetry (`OND`):** North persisted across all years (`12,000` in `2016`, `21,500–24,100 m²` in `2017–2026`), whereas South dropped to `0 m²` during `2019–2021` OND (corroborated by S1 SAR `0–2,200 m²`) before filling sharply to `18,100 m²` in `2022` and `19,600–23,300 m²` in `2023–2026`.
2. **Trend, Change-Point & Sensitivity Robustness:**
   - **Seasonal MK (`n = 22`):** $Z = +3.358, p = 0.000785$, Seasonal Sen `= +2,841.3 m²/yr`.
   - **Post-Monsoon MK / Sen:** $Z = +2.180, p = 0.02927$, Sen `= +2,871.4 m²/yr` [`95% CI: +400.0 to +4,175.0`]; across all `8` threshold/mask sensitivity runs, Sen stays within `+2,800.0` to `+3,175.0 m²/yr`.
   - **Pettitt Step-Change:** `2022` ($K = 30.0, p = 0.0485$), shifting mean OND area by **`+94.5%`** (`23,383.3` $\to$ `45,480.0 m²`).
   - **Holm–Bonferroni FWER:** Across 6 primary annual series, North compartment stays significant (`Holm p = 0.01038`); Riparian `NDVI` (`raw p = 0.0430, Holm p = 0.1289`) and Post-Monsoon `buf10` (`Holm p = 0.1171`) do not survive FWER correction.
3. **Climate Decoupling & Non-Causality:**
   - All precipitation windows show null linear/monotone correlation (`JJAS r = -0.074, p = 0.828`; `ON r = +0.189, p = 0.578`; `HydroYr r = -0.006, p = 0.986`); 4-variable OLS is non-significant (`R² = 0.390, Adj R² = -0.017, F p = 0.493`).
4. **Cross-Sensor Corroboration:**
   - **`AWEI_sh (buf10)` vs. IO Annual LULC (`2017–2023`, `40,901 px`):** `Acc = 98.49%`, **`F1 = 0.8630`**, **`IoU = 0.7591`**, **`Kappa = 0.8551`** (exceeding WorldCover-trained RF `IoU = 0.7127`).
   - **Sentinel-1 SAR RTC:** Independently captures the 2022 South compartment jump (`0–2,200 m²` in `2018–2021` $\to$ `12,500 m²` in `2022`).

---

## D. Remaining Limitations & Prohibited Inferences
- Physical fieldwork (`LIM-01`) and blind human photo-interpretation (`LIM-02`) remain absent; unsupported future forecasts (`2027–2035`), volumetric "capacity" wording, and causal operational attribution are excluded (`LIM-04`, `LIM-06`, `LIM-08`).

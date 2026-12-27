# Independent Validation Protocol & RF–AWEI Resolution (`VALIDATION_PROTOCOL.md`)

> **Critical Epistemic Disclosure:** No historical (`2016–2026`) on-site DGPS perimeter surveys, bathymetric depth measurements, water-quality lab assays, or completed blind human visual interpretations of sub-meter commercial imagery currently exist for Moti Jheel. Consequently, every pixel-level agreement metric reported in this repository reflects **cross-product / multi-sensor corroboration**, **not** physical ground-truth validation.

---

## 1. Resolution of the RF–AWEI Discrepancy (Module E)

Earlier drafts exhibited large divergence between `AWEI_sh` and `RandomForestClassifier` water-area estimates alongside circular training on `AWEI_sh`/`MNDWI` consensus masks. Executing `evaluate_ml_models.py` resolved both mechanisms explicitly:

1. **Spatial Domain Isolation (`rf_awei_resolution.yearly_comparison`):**
   - When evaluated unclipped across the `(108, 66)` scene, RF produced `3,300 m²` (`2020`) to **`27,300 m²` (`2023`)** of riparian false positives outside `basin_buf_mask`.
   - Even after strictly clipping RF to `buf10` (`710 px`), circular RF systematically over-predicted shallow moist edges and wet soils compared to `AWEI_sh` (e.g., `+15,700 m²` in 2017, `+10,900 m²` in 2019, `+21,100 m²` in 2023).
2. **Elimination of Circular Training Labels:**
   - `MultiSpectralRandomForest` (`B02, B03, B04, B08, B11, B12`) was retrained **exclusively** using independent **ESA WorldCover 2020** (`class 80`) water labels (`n = 5,843` pixels across basin + 250 m ring) and evaluated out-of-sample on **ESA WorldCover 2021**.
   - Holdout performance (`WorldCover 2021`, unclipped): **Overall Accuracy `97.40%`**, **Precision `0.5838`**, **Recall `0.9375`**, **F1 `0.7196`**, **IoU `0.5620`**, **Kappa `0.7067`**. Feature importances confirmed physical reliance on SWIR/NIR (`B11 = 0.425`, `B12 = 0.264`, `B08 = 0.188`).

---

## 2. Independent Earth-Observation Cross-Product Corroboration (Module J)

Using `independent_reference_layers.npz`, `AWEI_sh`, `MNDWI`, `NDWI`, and WorldCover-trained `RF` were benchmarked against independent global/radar products without modifying reference labels:

### 2.1 Agreement vs. ESA WorldCover 2021 (`5,843 px`, `208` water px = `3.56%`)
| Method (`buf10`-clipped) | Precision | Recall | F1-Score | IoU | Cohen's $\kappa$ | TP / FP / FN / TN |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`AWEI_sh > 0.0` (primary)** | `0.8412` | `0.9423` | **`0.8889`** | **`0.8000`** | **`0.8845`** | `196 / 37 / 12 / 5598` |
| `NDWI > 0.0` | `0.8482` | `0.9135` | `0.8796` | `0.7851` | `0.8750` | `190 / 34 / 18 / 5601` |
| `RF (WorldCover 2020)` | `0.7117` | `0.9375` | `0.8091` | `0.6794` | `0.8011` | `195 / 79 / 13 / 5556` |
| `MNDWI > 0.0` | `0.6656` | `0.9567` | `0.7850` | `0.6461` | `0.7756` | `199 / 100 / 9 / 5535` |

### 2.2 Pooled Multi-Year Agreement vs. IO Annual LULC (`2017–2023`, `40,901 px`)
| Method (`buf10`-clipped) | Overall Acc | Precision | Recall | F1-Score | IoU | Cohen's $\kappa$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`AWEI_sh > 0.0` (primary)** | **`98.49%`** | `0.9375` | `0.7995` | **`0.8630`** | **`0.7591`** | **`0.8551`** |
| `MNDWI > 0.0` | `98.25%` | `0.8621` | `0.8405` | `0.8512` | `0.7409` | `0.8418` |
| `NDWI > 0.0` | `98.33%` | `0.9554` | `0.7556` | `0.8439` | `0.7299` | `0.8352` |
| `RF (WorldCover 2020)` | `97.87%` | `0.7840` | `0.8868` | `0.8322` | `0.7127` | `0.8209` |

`AWEI_sh > 0.0` clipped to `buf10` outperforms `RF`, `MNDWI`, and `NDWI` on both F1/IoU against WorldCover 2021 and pooled IO LULC (`2017–2023`), justifying **spectral extraction (`AWEI_sh`) as the primary study method**.

### 2.3 Cross-Sensor Microwave & Landsat Corroboration
- **Sentinel-1 C-band SAR RTC (`2016–2026` OND, `VV < -16 dB` inside `buf10`):** Pooled `AWEI_sh` vs SAR (`7,810 px`): Recall of SAR water `92.16%` (`TP = 1,693, FN = 144`), Precision `46.04%` (`IoU = 0.4431, Kappa = 0.4377`). Critically, Sentinel-1 corroborates the **2022 South compartment fill**: South SAR `VV < -16 dB` area stayed `0–2,200 m²` in `2018–2021` before surging to `12,500 m²` in `2022` and staying `9,200–11,600 m²` through `2026`. Lower SAR open-water area relative to optical `AWEI_sh` physically reflects emergent macrophyte/algal roughness and wind-induced capillary ripples increasing radar backscatter above `-16 dB`.
- **Landsat 8 & 9 C2 L2 (`2022–2026` OND, excluding SLC-off `LE07`):** Closely tracks high post-refill extent (`2022: 44,800 vs S2 MNDWI 45,900 m²`, `2023: 48,100 vs 57,100 m²`, `2024: 47,800 vs 53,900 m²`, `2025: 46,000 vs 51,600 m²`, `2026: 37,600 vs 46,700 m²`).

### 2.4 Exploratory YOLOv8s-Seg Assessment
Evaluated across all `78,408 px` (`11` post-monsoon crops `2016–2026`), `YOLOv8s-Seg` yielded **`0` detections in 8 of 11 years**, aggregate `Recall = 0.2837`, `IoU = 0.2750`, `F1 = 0.4313`, `Kappa = 0.4183`. It is explicitly demoted as `EXPLORATORY_DEMOTED_FROM_PRIMARY_STUDY`.

---

## 3. Stratified Blind Reference Sampling Protocol (`data/validation/`)

To enable true independent validation before peer-reviewed journal submission, `generate_stratified_reference_protocol()` (`seed=42`) created an unbiased **`n = 300`** validation sample (`data/validation/stratified_reference_protocol.{csv,geojson}`):
- `75` pixels from `south_compartment_interior`
- `75` pixels from `north_compartment_interior`
- `75` pixels from `shoreline_10m_edge_buffer` (explicitly targeting shoreline/shadow/shallow ambiguity)
- `75` pixels from `riparian_250m_ring`

**Status:** `SAMPLING_DESIGN_READY_FOR_BLIND_HUMAN_INTERPRETATION` (`human_reference_label = UNLABELED_PENDING_BLIND_INTERPRETATION`).

### Required Protocol Before Manuscript Acceptance
1. **Blind Photo-Interpretation:** An independent analyst (blinded to `AWEI_sh`, `MNDWI`, and `RF` predictions) overlays `stratified_reference_protocol.geojson` onto sub-meter (`<= 1 m`) commercial archives (e.g., Google Earth historical imagery or Planet SkySat matching Oct–Dec `2019–2025` acquisition windows) and fills `human_reference_label` (`0` = non-water, `1` = open water, `2` = aquatic vegetation/uncertain), `reference_imagery_source`, and `reference_date`.
2. **Present-Day Field Campaign:** Conduct differential GPS (`<= 0.5 m` CEP) waterline walks around `way 33099232` & `way 33099233` paired with single-day Sentinel-2 overpass dates, turbidity/depth spot checks, and aquatic-weed cover mapping. Note that historical `2016–2025` field conditions cannot be measured retroactively and remain permanently reliant on multi-sensor optical/SAR archives plus historical VHR imagery.


# JalDrishti — Complete Single-File Technical Audit & Research Documentation (`COMPLETE_RESEARCH_AUDIT.md`)

**Target Repository:** `/Users/anika/Downloads/Utkarsh/NCSC` (JalDrishti v2.0.0)  
**Study Site:** Moti Jheel, Kanpur, Uttar Pradesh, India ($26.4761^\circ\text{N}, 80.3141^\circ\text{E}$; UTM Zone 44N / `EPSG:32644`)  
**Audit Standard:** Evidence-based inspection of actual source code, checkpoints, raw data, tests, and generated outputs. No existing project files were modified.

---

## 1. Capability Status Summary

| Capability | Status | Evidence |
| :--- | :--- | :--- |
| Sentinel-2 L2A STAC COG ingestion & NDWI (`B03`, `B08`) | `IMPLEMENTED AND VERIFIED` | `fetch_real_water_areas.py` |
| NASA POWER MERRA-2 JJAS rainfall (`PRECTOTCORR`) | `IMPLEMENTED AND VERIFIED` | `fetch_real_rainfall.py` |
| OSM Overpass lake boundary retrieval | `PARTIALLY IMPLEMENTED` | `fetch_lake_boundary_osm.py` (`osm_elements_found: 0` -> synthetic ellipse fallback) |
| MNDWI, AWEI_sh, QA60 & SCL cloud masking | `IMPLEMENTED AND VERIFIED` | `jaldrishti/preprocessing/` (unused in production pipeline) |
| Mann-Kendall trend test & Sen's slope | `IMPLEMENTED AND VERIFIED` | `jaldrishti/statistics/mann_kendall.py`, `sens_slope.py` |
| Pearson & Spearman rainfall correlation | `IMPLEMENTED AND VERIFIED` | `jaldrishti/statistics/rainfall_correlation.py` |
| OLS linear future projections (2027–2035) | `IMPLEMENTED BUT UNVALIDATED` | `jaldrishti/statistics/future_projections.py` |
| Multi-Spectral Random Forest | `PARTIALLY IMPLEMENTED` | `jaldrishti/models/random_forest_classifier.py` (untrained dead code) |
| YOLOv8s-Seg instance segmentation | `IMPLEMENTED BUT UNVALIDATED` | `models/jaldrishti_90plus_precision_model.pt` (Colab weights; unused on Moti Jheel) |
| GPX UTM polygon area & validation | `IMPLEMENTED AND VERIFIED` | `jaldrishti/validation/ground_truth.py` |
| IKS elder interview analyzer | `PARTIALLY IMPLEMENTED` | `jaldrishti/community_iks/interview_analyzer.py` (template CSV) |
| `config.yaml` loader | `PARTIALLY IMPLEMENTED` | `jaldrishti/config.py` (`config.yaml` missing) |
| Google Earth Engine (`gee/*.js`, `earthengine-api`) | `NOT FOUND` | Documented in `README.md` only |
| Landsat, JRC GSW, NDVI, NDBI, Temp, Humidity | `NOT FOUND` | Absent from codebase |
| Seasonal Mann-Kendall, pre-whitening, change-point detection | `NOT FOUND` | Absent from `jaldrishti/statistics/` |

---

## 2. Actual System Architecture

```mermaid
flowchart TD
    PC["Microsoft Planetary Computer STAC<br/>(Sentinel-2 L2A: B03, B08)"] --> FWA["fetch_real_water_areas.py"]
    NASA["NASA POWER API<br/>(MERRA-2 PRECTOTCORR)"] --> FRR["fetch_real_rainfall.py"]
    OSM["OSM Overpass API<br/>(0 elements -> Ellipse Fallback)"] --> FLB["fetch_lake_boundary_osm.py"]

    FWA --> CSV_W["data/raw/moti_jheel_real_areas.csv + 11 PNG masks"]
    FRR --> CSV_R["data/raw/kanpur_real_monsoon_rainfall.csv"]
    FLB --> GPX["data/ground_truth/moti_jheel_perimeter.gpx"]

    CSV_W & CSV_R --> RRA["run_real_data_analysis.py<br/>(Excludes 2026-06 flood, extrapolates 2026)"]
    RRA --> STATS["jaldrishti/statistics/<br/>(Mann-Kendall, Sen's Slope, Correlation, OLS)"]
    STATS --> OUT["outputs/reports/REAL_DATA_ANALYSIS.json"]
    CSV_W & CSV_R --> CHARTS["outputs/charts/, FINAL_SUBMISSION_PACKAGE/, RESULTS/"]
```

---

## 3. Data Sources & Remote Sensing

1. **Sentinel-2 L2A (`fetch_real_water_areas.py`):** Streams `B03` ($560\text{ nm}$) and `B08` ($842\text{ nm}$) at $10\text{ m}$ GSD over `[80.2991, 26.4641, 80.3291, 26.4881]` using hardcoded tile `T44RMQ` origin `(399960.0, 3000000.0)`. Computes $\text{NDWI} = (B_{03} - B_{08})/(B_{03} + B_{08}) > 0.0$ and multiplies water pixel count by $100\text{ m}^2$. **Critical flaw:** Never clips to Moti Jheel's polygon and never calls `cloud_mask.py`.
2. **NASA POWER (`fetch_real_rainfall.py`):** Retrieves monthly `PRECTOTCORR` (2016–2025) and sums JJAS totals (`700.43 mm` to `1,088.74 mm`, mean `818.79 mm`); 2026 is mean-imputed.
3. **Boundary (`fetch_lake_boundary_osm.py`):** `data/ground_truth/moti_jheel_osm_data.json` records `osm_elements_found: 0`, so `moti_jheel_perimeter.gpx` is a synthetic 60-point ellipse (`600m × 105m`, `45°`, `49,156.08 m²`), despite reports claiming a `"13-node OSM polygon"`.

---

## 4. Machine Learning & Computer Vision

- **Random Forest (`jaldrishti/models/random_forest_classifier.py`):** Untrained 50-tree `scikit-learn` wrapper; no dataset exists.
- **YOLOv8s-Seg (`models/jaldrishti_90plus_precision_model.pt`):** Single-class (`{0: 'water_body'}`) checkpoint trained in Google Colab (`/content/jaldrishti_high_precision_dataset/dataset.yaml`, 60 epochs, `imgsz=640`, `ultralytics 8.4.137`). Stored `train_metrics`: Box P `0.8078`, Box R `0.6161`, Box mAP50 `0.7078`, Mask P `0.7996`, Mask R `0.5717`, Mask mAP50 `0.6399`, Mask mAP50-95 `0.3131`—lower than the `84.77%` / `90plus` claims. Never executed on Moti Jheel.

---

## 5. Statistical Methods & Verified Results

From `outputs/reports/REAL_DATA_ANALYSIS.json` (`n = 11`, 2016–2026, with 2026-06-24 `172,000 m²` replaced by `58,100 m²`):
- **Measured Series (2016–2025 Nov):** `37,500`, `33,400`, `38,400`, `27,400` (2019 low), `39,300`, `42,000`, `50,100`, `50,900`, `54,600`, `56,500 m²`.
- **Mann-Kendall:** `trend = "increasing"`, $S = 47$, $Z = +3.5811$, $p = 0.000342$, $\tau = +0.8545$.
- **Sen's Slope:** $+2,700.0\text{ m}^2/\text{year}$ ($+7.20\%/\text{year}$).
- **Rainfall Correlation:** Pearson $r = -0.3267$ ($p = 0.3268$, $R^2 = 0.1067$), Spearman $\rho = -0.1909$ ($p = 0.5739$). Note bug in `rainfall_correlation.py:66`: `pearson_r < 0.35` lacks `abs()`.
- **OLS Future Projections:** `+2,743.64 m²/yr` (`R² = 0.7975`), reaching `82,792.7 m²` by 2035 (exceeds physical lake size). Contradicts hardcoded negative defaults in `prevention_and_precaution_engine.py`.

---

## 6. Reproducibility, Tests & Research Readiness

- **Unit Tests:** `./venv/bin/python -m unittest discover tests/ -v` passes `11/11` tests (`0.006s`), testing only pure math helpers.
- **Environment Gaps:** `config.yaml` is missing (`config.py` fails); `requirements.txt` omits `pystac-client`, `planetary-computer`, `tifffile`, `zarr`, `fpdf2`, `reportlab`, `pypdf` and includes unused `earthengine-api`, `geemap`, `pytest`, etc.; `numpy==2.4.6` in `venv` conflicts with `requirements.txt` (`<2.0.0`).
- **Journal Readiness:** **Not ready for peer-reviewed submission** due to unclipped 3×3 km NDWI aggregation, absence of ground-truth/accuracy assessment, unapplied cloud masking, inclusion of extrapolated 2026 data in hypothesis tests, template IKS data (`iks_interviews.csv`) + hardcoded chart values, and unintegrated/unvalidated ML models.


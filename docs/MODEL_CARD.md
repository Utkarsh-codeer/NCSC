# Model Card — JalDrishti Water Classification & ML Audit (`MODEL_CARD.md`)

**Primary Water-Mapping Method:** Physics-based `AWEI_sh > 0.0` (Feyisa et al., 2014) on PB `>= 04.00`-harmonized Sentinel-2 L2A bands clipped to OSM twin reservoirs + 10 m shoreline buffer (`buf10`).  
**Exploratory Methods:** 6-band Random Forest retrained on independent ESA WorldCover 2020 labels (`IoU = 0.5620` on 2021 holdout; `IoU = 0.7127` pooled vs IO LULC 2017–2023) and Colab-trained `YOLOv8s-Seg` (`Recall = 0.2837`, `IoU = 0.2750` on Moti Jheel RGB — **demoted from primary quantitative analysis**).

---

## 1. Performance & Corroboration Summary (`outputs/reports/ML_AND_VALIDATION_AUDIT.json`)

| Classifier / Index | Evaluation Basis | Accuracy | Precision | Recall | F1-Score | IoU | Cohen's $\kappa$ |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`AWEI_sh > 0.0 (buf10)`** | Pooled vs IO Annual LULC (`2017–2023`, `40,901 px`) | `98.49%` | `0.9375` | `0.7995` | **`0.8630`** | **`0.7591`** | **`0.8551`** |
| `MNDWI > 0.0 (buf10)` | Pooled vs IO Annual LULC (`2017–2023`) | `98.25%` | `0.8621` | `0.8405` | `0.8512` | `0.7409` | `0.8418` |
| `NDWI > 0.0 (buf10)` | Pooled vs IO Annual LULC (`2017–2023`) | `98.33%` | `0.9554` | `0.7556` | `0.8439` | `0.7299` | `0.8352` |
| `RF (6 BOA bands, WorldCover 2020)` | Pooled vs IO Annual LULC (`2017–2023`, `buf10`) | `97.87%` | `0.7840` | `0.8868` | `0.8322` | `0.7127` | `0.8209` |
| `RF (6 BOA bands, WorldCover 2020)` | Out-of-sample holdout vs ESA WorldCover `2021` (unclipped) | `97.40%` | `0.5838` | `0.9375` | `0.7196` | `0.5620` | `0.7067` |
| `YOLOv8s-Seg (640x640 RGB)` | Direct inference on `2016–2026` OND crops vs `AWEI_sh` (`78,408 px`) | `96.49%` | `0.8999` | **`0.2837`** | `0.4313` | **`0.2750`** | `0.4183` |

## 2. Intended Use & Scientific Constraints
- **RF Usage Constraint:** Retraining RF on ESA WorldCover `2020` eliminated circular `AWEI`/`MNDWI` training leakage and confirmed physical SWIR reliance (`B11 = 0.425`, `B12 = 0.264`), yet simpler unparameterized `AWEI_sh > 0.0` achieved higher pooled `IoU` (`0.7591` vs `0.7127`) and lower riparian false-positive drift.
- **YOLOv8s-Seg Demotion:** Produced zero detections in `8/11` post-monsoon years (`2016–2021`, `2023`, `2024`) due to lack of SWIR physics in `10 m` RGB crops and Colab training-domain mismatch. Retained solely for transparent ablation reporting.
- **Ground-Truth Requirement:** See [VALIDATION_PROTOCOL.md](file:///Users/anika/Downloads/Utkarsh/NCSC/docs/VALIDATION_PROTOCOL.md) for the `n = 300` blind interpretation protocol required prior to field-validated accuracy claims.

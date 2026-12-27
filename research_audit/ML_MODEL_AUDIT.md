# JalDrishti — Machine Learning, RF–AWEI Resolution & CV Audit (`ML_MODEL_AUDIT.md`)

All machine-learning and computer-vision components were audited in `evaluate_ml_models.py` (`outputs/reports/ML_AND_VALIDATION_AUDIT.json`) and evaluated without circular spectral-index training leakage.

---

## 1. Resolution of RF–AWEI Discrepancy (Module E)

Prior circular runs trained RF on `AWEI_sh + MNDWI` interior labels with balanced sampling, causing systematic over-prediction across shallow damp edges (`+10,900` to `+21,100 m²` inside `buf10`) and riparian false positives outside the basin (`3,300` to `27,300 m²`).

To break circularity cleanly:
- **Retraining Source:** `MultiSpectralRandomForest` (`n_estimators=100`, `min_samples_split=5`, `seed=42`) trained on raw `6` Sentinel-2 BOA bands (`B02, B03, B04, B08, B11, B12`) using **independent ESA WorldCover 2020** (`class 80` water) across all `5,843 px` (`buf10 + 250 m ring`).
- **Temporal Holdout vs. ESA WorldCover 2021 (unclipped):** Accuracy `97.40%`, Precision `0.5838`, Recall `0.9375`, `F1 = 0.7196`, **`IoU = 0.5620`**, `Kappa = 0.7067` (`TP=195, FP=139, FN=13, TN=5496`).
- **Physical Feature Importances:** `B11 (SWIR1) = 0.4252`, `B12 (SWIR2) = 0.2635`, `B08 (NIR) = 0.1877`, `B03 = 0.0487`, `B04 = 0.0419`, `B02 = 0.0331`.

---

## 2. Head-to-Head Cross-Product Corroboration (`ML_AND_VALIDATION_AUDIT.json`)

Evaluated across `40,901 px` of **Impact Observatory / Esri Annual LULC (`2017–2023`)** inside `buf10` (`5.96%` water prevalence):

| Classifier (`buf10`-clipped) | Overall Acc | Precision | Recall | F1-Score | IoU | Cohen's $\kappa$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`AWEI_sh > 0.0` (Primary Method)** | **`98.49%`** | `0.9375` | `0.7995` | **`0.8630`** | **`0.7591`** | **`0.8551`** |
| `MNDWI > 0.0` | `98.25%` | `0.8621` | `0.8405` | `0.8512` | `0.7409` | `0.8418` |
| `NDWI > 0.0` | `98.33%` | `0.9554` | `0.7556` | `0.8439` | `0.7299` | `0.8352` |
| `RF (trained WorldCover 2020)` | `97.87%` | `0.7840` | `0.8868` | `0.8322` | `0.7127` | `0.8209` |

Evaluated against **ESA WorldCover 2021** (`5,843 px`), `AWEI_sh (buf10)` likewise led all methods (`IoU = 0.8000, F1 = 0.8889, Kappa = 0.8845` vs RF `IoU = 0.6794`), confirming spectral physics (`AWEI_sh`) as the superior primary methodology.

---

## 3. Exploratory YOLOv8s-Seg Audit (Module I — Demoted)

- **Checkpoint (`models/jaldrishti_90plus_precision_model.pt`):** Single-class `water_body` model trained in Google Colab (`/content/jaldrishti_high_precision_dataset/dataset.yaml`, 60 epochs; missing external corpus). Checkpoint `train_metrics`: Box mAP@50 `0.7078`, Mask P `0.7996`, Mask R `0.5717`, Mask mAP@50 `0.6399`, Mask mAP@50-95 `0.3131`.
- **Preprocessing Audit:** `RGB (B04, B03, B02)` × `3.5` clipped to `[0, 255]`, bilinearly upscaled `(108, 66) -> (640, 640)`, NMS `conf=0.25, iou=0.70`, nearest-neighbor back-projection.
- **Aggregate Transfer Performance (`2016–2026` OND, `78,408 px` vs `AWEI_sh`):** Precision `0.8999`, **Recall `0.2837`**, `F1 = 0.4313`, **`IoU = 0.2750`**, `Kappa = 0.4183`.
- **Year-by-Year Breakdown:** **0 detections in 8/11 years** (`2016–2021`, `2023`, `2024`), firing only in `2022` (`2` boxes, `IoU = 0.8013`), `2025` (`2` boxes, `IoU = 0.8529`), and `2026` (`1` box, `IoU = 0.5033`).
- **Decision (`status = EXPLORATORY_DEMOTED_FROM_PRIMARY_STUDY`):** Demoted from quantitative water estimation due to domain mismatch and missing SWIR bands on 10 m RGB imagery.

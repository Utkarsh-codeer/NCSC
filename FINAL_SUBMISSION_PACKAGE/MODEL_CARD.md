# Model Card — JalDrishti AI & Water Classification Subsystem

---

## 1. Model Overview

| Model / Method | Primary Task | Architecture | Input Modality | Evaluation Basis |
| :--- | :--- | :--- | :--- | :--- |
| **AWEI_sh / MNDWI / NDWI** | Multi-spectral surface-water extraction | Physics-based spectral thresholds (`> 0.0`) | Sentinel-2 L2A (`B02, B03, B08, B11, B12`, 10m) | Clipped to OSM twin-reservoir polygon; cross-checked with Landsat C2 L2 & JRC GSW |
| **MultiSpectralRandomForest** | Supervised pixel-level water classification | `RandomForestClassifier` (100 trees, Gini split) | 11-feature Sentinel-2 stack (`B02..B12, NDWI, MNDWI, AWEI_sh, NDVI, NDBI`) | Temporal holdout: Train 2016–2021, Test 2022–2026 against spectral consensus proxy |
| **YOLOv8s-Seg** | Supplementary RGB water instance segmentation | YOLOv8s-Seg (`nc=1`, `water_body`, `640x640x3`) | True-color RGB Sentinel-2 crops (`B04, B03, B02`) | Evaluated directly on Moti Jheel 2016–2026 RGB crops vs. `AWEI_sh` |

---

## 2. Multi-Spectral Random Forest (`jaldrishti/models/random_forest_classifier.py`)

- **Features (11):** `B02`, `B03`, `B04`, `B08`, `B11`, `B12`, `NDWI`, `MNDWI`, `AWEI_sh`, `NDVI`, `NDBI`.
- **Training & Testing Protocol (`evaluate_ml_models.py`):**
  - **Train Split:** Balanced sampling of unambiguous water pixels (`basin_buf & AWEI_sh > 0 & MNDWI > 0`) and riparian non-water pixels (`riparian_ring & AWEI_sh <= 0 & MNDWI <= 0`) across **2016–2021** pre- and post-monsoon composites.
  - **Test Split:** Held-out **2022–2026** pre- and post-monsoon composites (strict temporal separation).
  - **Metrics Recorded:** Overall Accuracy, Precision, Recall, F1-Score, IoU, and Cohen's Kappa in `outputs/reports/ML_EVALUATION.json`.
- **Important Caveat:** Because no field GPS pixel labels exist, Random Forest evaluation measures agreement against a multi-spectral consensus proxy (`AWEI_sh` + `MNDWI` inside basin vs. riparian ring), not independent in-situ ground truth.

---

## 3. YOLOv8s-Seg (`models/jaldrishti_90plus_precision_model.pt`)

- **Checkpoint Provenance (verified via `torch.load`):**
  - Architecture: `YOLOv8s-Seg` (`yolov8s-seg.yaml`, `ultralytics==8.4.137`, single class `{0: 'water_body'}`).
  - Training Origin: Google Colab (`/content/jaldrishti_high_precision_dataset/dataset.yaml`), 60 epochs, `imgsz=640`, `batch=16`, `lr0=0.0015`. External training dataset is not stored in this repository.
  - **Checkpoint Validation Metrics (`ckpt['train_metrics']`):**
    - Box Precision: `0.8078`, Box Recall: `0.6161`, Box mAP@50: `0.7078`, Box mAP@50-95: `0.4701`.
    - Mask Precision: `0.7996`, Mask Recall: `0.5717`, Mask mAP@50: `0.6399`, Mask mAP@50-95: `0.3131`.
- **Moti Jheel Inference Evaluation (`evaluate_ml_models.py`):**
  - Run directly on real 2016–2026 post-monsoon Sentinel-2 RGB crops of Moti Jheel (`conf=0.25` and `conf=0.50`) and benchmarked pixel-for-pixel against `AWEI_sh` (`outputs/reports/ML_EVALUATION.json`).
  - Note: Optical 10 m RGB lacks SWIR bands (`B11`, `B12`), limiting YOLOv8s-Seg boundary precision on small urban reservoirs relative to multi-spectral physics indices (`MNDWI`, `AWEI_sh`).

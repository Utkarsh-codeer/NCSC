# JalDrishti — Machine Learning & Computer Vision Audit (`ML_MODEL_AUDIT.md`)

All ML/CV models have been wired into `evaluate_ml_models.py`, executed on real cached Sentinel-2 L2A composites (`data/processed/moti_jheel_seasonal_composites.npz`), and recorded in `outputs/reports/ML_EVALUATION.json`.

---

## 1. Multi-Spectral Random Forest (`jaldrishti/models/random_forest_classifier.py`)

- **Status:** `IMPLEMENTED BUT UNVALIDATED` against field GPS labels (evaluated via non-circular temporal holdout against `AWEI_sh` spectral proxy).
- **Non-Circular Design:** Trained strictly on the **6 raw BOA reflectance bands** (`B02, B03, B04, B08, B11, B12`; `100` trees, `min_samples_split=5`, `random_state=42`)—omitting `MNDWI`/`AWEI_sh` features to avoid circular leakage.
- **Train Split (2016–2021, 12 seasonal composites):** `4,752` balanced samples (`2,376` interior consensus water + `2,376` riparian non-water).
- **Test Split (2022–2026, 10 held-out seasonal composites):** **ALL 58,430 valid pixels** across the basin + 250 m riparian ring (`3,976` water, `54,454` non-water vs. basin-clipped `AWEI_sh > 0.0`).
- **Held-Out 2022–2026 Benchmark Results (`outputs/reports/ML_EVALUATION.json`):**

| Method / Model | Accuracy (%) | Precision | Recall | F1-Score | IoU | Cohen Kappa |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **AWEI_sh (> 0.0, unclipped)** | 99.49% | 0.9307 | 1.0000 | 0.9641 | 0.9307 | 0.9614 |
| **McFeeters NDWI (> 0.0, unclipped)** | 98.98% | 0.8941 | 0.9638 | 0.9276 | 0.8650 | 0.9221 |
| **Xu MNDWI (> 0.0, unclipped)** | 98.46% | 0.8520 | 0.9371 | 0.8926 | 0.8060 | 0.8843 |
| **Multi-Spectral RF (6 raw BOA bands)** | 98.33% | 0.8419 | 0.9283 | 0.8830 | 0.7905 | 0.8740 |

- **Feature Importances (RF):** `B11 (SWIR1) = 0.4170`, `B08 (NIR) = 0.2801`, `B12 (SWIR2) = 0.2185`, `B04 = 0.0388`, `B03 = 0.0348`, `B02 = 0.0109` — confirming physical reliance on SWIR/NIR absorption.

---

## 2. YOLOv8s-Seg (`models/jaldrishti_90plus_precision_model.pt`)

- **Status:** `IMPLEMENTED AND VERIFIED` (runtime compatibility fixed by pinning `numpy==1.26.4`; empirically benchmarked on Moti Jheel RGB crops).
- **Checkpoint Origin (`torch.load`):** Trained in Google Colab (`/content/jaldrishti_high_precision_dataset/dataset.yaml`, 60 epochs, `imgsz=640`, single class `{0: 'water_body'}`). External dataset is absent from the repository.
- **Checkpoint `train_metrics`:** Box P `0.8078`, Box R `0.6161`, Box mAP@50 `0.7078`, Mask P `0.7996`, Mask R `0.5717`, Mask mAP@50 `0.6399`, Mask mAP@50-95 `0.3131`.
- **Real Moti Jheel RGB Inference (2016–2026 Post-Monsoon, `conf=0.25`):**
  - **Aggregate vs. `AWEI_sh`:** Accuracy `96.44%`, Precision `0.8783`, **Recall `0.2790`**, **F1 `0.4235`**, **IoU `0.2686`**, **Cohen Kappa `0.4101`**.
  - **Failure Mode Identified:** In **8 of 11 years** (`2016–2021`, `2023`, `2024`), the model yielded **0 detections**, succeeding only in `2022` (`IoU = 0.8547`), `2025` (`IoU = 0.4694`), and `2026` (`IoU = 0.8036`).
  - **Scientific Conclusion:** Standard 3-channel RGB CNN weights trained on external tiles do not generalize reliably to small urban reservoirs at 10 m resolution compared with SWIR/NIR multi-spectral methods.

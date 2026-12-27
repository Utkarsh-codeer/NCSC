# JalDrishti — Machine Learning & Computer Vision Audit (`ML_MODEL_AUDIT.md`)

This audit inspects every ML/CV component in `jaldrishti/models/`, `models/`, and root scripts, separating **verified checkpoint metadata** from **unwired code** and **unsubstantiated documentation claims**.

---

## 1. Inventory of ML / CV Components

| Component | File / Artifact | Status | Role in Actual Pipeline |
| :--- | :--- | :--- | :--- |
| **NDWI Fixed Threshold** | `jaldrishti/models/ndwi_baseline.py` & `fetch_real_water_areas.py` | `IMPLEMENTED AND VERIFIED` | **Sole method** used to generate all 2016–2026 water area measurements. |
| **Multi-Spectral Random Forest** | `jaldrishti/models/random_forest_classifier.py` | `PARTIALLY IMPLEMENTED` (dead code) | Never trained, never evaluated, no dataset exists. |
| **YOLOv8s-Seg Weights** | `models/jaldrishti_90plus_precision_model.pt` | `IMPLEMENTED BUT UNVALIDATED` | Trained in Colab on external dataset; only loaded in `test_ai_model()` to print hardcoded text; never run on Moti Jheel. |
| **YOLO Evaluation Harness** | `jaldrishti/models/yolo_segmentation_eval.py` | `PARTIALLY IMPLEMENTED` (unwired) | `YOLOSegmentationEvaluator` class exists; never called in pipeline or tests. |
| **YOLO Training & Data Scripts** | `train_yolo.py`, `prepare_yolo_dataset.py`, `download_github_water_dataset.py` | `PARTIALLY IMPLEMENTED` | Local scripts for `yolov8n-seg.pt` on synthetic PIL shapes or GitHub river tiles; did not produce the `.pt` file in `models/`. |
| **Model Comparison Benchmark** | `jaldrishti/validation/model_comparison.py` | `PARTIALLY IMPLEMENTED` (dead code) | Never called anywhere. |

---

## 2. Deep Audit: `models/jaldrishti_90plus_precision_model.pt`

Direct inspection of the PyTorch checkpoint (`23,858,676` bytes) via `torch.load(..., map_location='cpu')` reveals:

- **Architecture & Version:** `YOLOv8s-Seg` (`yolov8s-seg.yaml`, `depth_multiple: 0.33`, `width_multiple: 0.5`, `nc: 1`, `ch: 3`, `Segment` head with 32 prototype masks), trained with `ultralytics==8.4.137`.
- **Class Mapping:** `{0: 'water_body'}` (single-class binary water segmentation—**not** the 3-class `water_body` / `hyacinth_weed` / `built_encroachment` schema documented in `docs/MODEL_CARD.md` and `prepare_yolo_dataset.py`).
- **Training Origin & Configuration (from `ckpt['train_args']`):**
  - Trained on `2026-09-01T09:33:30+00:00` in Google Colab (`data: '/content/jaldrishti_high_precision_dataset/dataset.yaml'`, `device: '0'`).
  - **Hyperparameters:** `epochs=60`, `batch=16`, `imgsz=640`, `optimizer='auto'`, `lr0=0.0015`, `lrf=0.01`, `momentum=0.937`, `weight_decay=0.0005`, `iou=0.7`, `amp=True`, `seed=0`, `mosaic=1.0`, `flipud=0.5`, `fliplr=0.5`, `hsv_h=0.015`, `hsv_s=0.7`, `hsv_v=0.4`.
- **Dataset Provenance Gap:** Neither `/content/jaldrishti_high_precision_dataset/dataset.yaml`, nor the Colab training notebook/script, nor image/annotation counts exist in the repository.

### 2.1 Checkpoint Evaluation Metrics vs. Claimed Metrics

| Metric | Checkpoint `train_metrics` (Actual) | Claimed in `fetch_all_real_data_and_run.py:59` & Docs |
| :--- | :--- | :--- |
| **Box Precision (`metrics/precision(B)`)** | **0.80778 (80.78%)** | 84.77% (at `conf=0.50`) / "90plus" in filename |
| **Box Recall (`metrics/recall(B)`)** | **0.61606 (61.61%)** | Not reported |
| **Box mAP@50 (`metrics/mAP50(B)`)** | **0.70778 (70.78%)** | Not reported |
| **Box mAP@50-95 (`metrics/mAP50-95(B)`)** | **0.47014 (47.01%)** | Not reported |
| **Mask Precision (`metrics/precision(M)`)** | **0.79963 (79.96%)** | Not reported |
| **Mask Recall (`metrics/recall(M)`)** | **0.57173 (57.17%)** | Not reported |
| **Mask mAP@50 (`metrics/mAP50(M)`)** | **0.63986 (63.99%)** | Not reported |
| **Mask mAP@50-95 (`metrics/mAP50-95(M)`)** | **0.31314 (31.31%)** | Not reported |
| **Validation Losses** | `box=1.2269`, `seg=2.0165`, `cls=0.9931`, `dfl=1.0230` | Not reported |
| **F1-Score** | Not stored (computed from P/R: Box ~0.70, Mask ~0.67) | Not reported |

**Critical Findings:**
1. **Metric Discrepancy:** The filename (`jaldrishti_90plus_precision_model.pt`) and `fetch_all_real_data_and_run.py` (`84.77%`) overstate the checkpoint's stored validation precision (`80.78%` box, `79.96%` mask) and omit the modest mask recall (`57.17%`) and mask mAP@50-95 (`31.31%`).
2. **No Target-Site Evaluation:** The model has **not** been evaluated on Moti Jheel imagery, nor compared against the NDWI baseline on Moti Jheel.
3. **Training-Inference Disconnect:** `fetch_real_water_areas.py` does not use YOLO at all; it uses raw `NDWI > 0.0`.

---

## 3. Random Forest Classifier (`jaldrishti/models/random_forest_classifier.py`)

- **Architecture:** `sklearn.ensemble.RandomForestClassifier(n_estimators=50, min_samples_split=5, random_state=42)`.
- **Features:** `["B2", "B3", "B4", "B8", "B11", "B12", "NDWI", "MNDWI"]`.
- **Status:** `PARTIALLY IMPLEMENTED` (code wrapper only). No training dataset (`100 labeled points` described in `docs/MODEL_CARD.md`) exists in `data/`, no `.fit()` call occurs in any script, and no accuracy/F1 metrics have been generated.


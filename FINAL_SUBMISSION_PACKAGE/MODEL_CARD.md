# Model Card — JalDrishti AI Subsystem
**Standard Model Documentation for Supervised Multi-Spectral Classification & High-Res Instance Segmentation**

---

## 1. Model Overview

| Model Identifier | Primary Task | Underlying Architecture | Input Data Modality | Intended Execution Environment |
| :--- | :--- | :--- | :--- | :--- |
| **JalDrishti-RF-v1** | Pixel-level water classification | Random Forest (50 Decision Trees, Gini split) | Sentinel-2 L2A 8-band feature vector ($B2..B12, \text{NDWI}, \text{MNDWI}$) | Google Earth Engine / scikit-learn (CPU) |
| **JalDrishti-YOLO-v1** | High-res shoreline & boundary segmentation | YOLOv8n-Seg (PyTorch / Ultralytics) | High-res Aerial/Drone RGB ($640\times640\times3$) | Local PyTorch / Free Google Colab |

---

## 2. Model 1: Multi-Spectral Random Forest (JalDrishti-RF-v1)

### 2.1 Intended Use
* **Primary Objective**: Classify every 10m Sentinel-2 pixel within the Area of Interest (AOI) as either `1` (Water) or `0` (Non-Water) across 2016–2026.
* **Why Chosen**: Supervised decision trees naturally handle non-linear boundaries in multi-spectral feature space and assign high weight to the Shortwave Infrared band (B11), which strongly absorbs in water while reflecting in built structures.

### 2.2 Training & Evaluation Data
* **Sample Count**: 100 labeled points manually sampled within the AOI across wet and dry seasons.
* **Class Balance**: 50 Water points, 50 Non-Water points (Stratified).
* **Train/Test Split**: 70% Training ($n=70$), 30% Independent Validation ($n=30$).
* **Features**:
  1. `B2` (Blue, 490 nm)
  2. `B3` (Green, 560 nm)
  3. `B4` (Red, 665 nm)
  4. `B8` (NIR, 842 nm)
  5. `B11` (SWIR1, 1610 nm)
  6. `B12` (SWIR2, 2190 nm)
  7. `NDWI` = $(B3 - B8) / (B3 + B8)$
  8. `MNDWI` = $(B3 - B11) / (B3 + B11)$

### 2.3 Evaluation Metrics
* **Target Overall Accuracy**: $\ge 90.0\%$
* **Target F1-Score**: $\ge 0.88$
* **Comparison**: Explicitly benchmarked against raw McFeeters NDWI thresholding ($\text{NDWI} > 0.0$).

---

## 3. Model 2: YOLOv8-Seg Instance Segmentation (JalDrishti-YOLO-v1)

### 3.1 Intended Use & Scoping
* **Primary Objective**: Extract fine-grained shoreline polygons and identify surface anomalies (floating vegetation mats, waste accumulation, concrete boundary wall encroachments) on high-resolution RGB imagery.
* **Explicit Boundary**: This model is NOT applied to 10m Sentinel-2 rasters (where SWIR/NIR physics in Random Forest are far superior). It is reserved for high-resolution aerial or field drone snapshots.

### 3.2 Architecture & Parameters
* **Base Weights**: `yolov8n-seg.pt` (Nano architecture, 3.2M parameters).
* **Target Classes**:
  - `0`: `water_surface`
  - `1`: `vegetation_mat` (Water Hyacinth)
  - `2`: `built_structure` (Encroachment)
* **Annotation Format**: YOLO polygon format (`class x1 y1 x2 y2 ... xn yn` normalized coordinates).
* **Evaluation Metric**: Mean Intersection over Union (mIoU) on held-out test scenes.

---

## 4. Ethical Considerations & Limitations
* **Resolution Limitations**: Random Forest is constrained by the 10m spatial resolution of Sentinel-2; water bodies $< 120\text{m}$ across experience significant edge distortion.
* **Non-Volumetric**: Models detect surface water *extent*, not depth or storage capacity.
* **Environmental Domain Shift**: Models trained on North Indian alluvial plains may require fine-tuning before being deployed on coastal lagoons or high-altitude glacial lakes.

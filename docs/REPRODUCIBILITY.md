# Reproducibility & Clean-Run Verification Guide (`REPRODUCIBILITY.md`)

---

## 1. Tested Software Environment

- **Operating System / Architecture:** `macOS-13.7.7-x86_64` (Intel 64-bit)
- **Python Version:** `3.11.3` (`./venv/bin/python`)
- **Pinned Lockfile:** [`requirements.lock.txt`](file:///Users/anika/Downloads/Utkarsh/NCSC/requirements.lock.txt) (`numpy==1.26.4`, `pandas==3.0.5`, `scipy==1.17.1`, `scikit-learn==1.9.0`, `shapely==2.1.2`, `pyproj==3.7.2`, `pystac-client==0.9.0`, `planetary-computer==1.0.0`, `tifffile==2026.3.3`, `zarr==3.1.6`, `torch==2.2.2`, `ultralytics==8.4.118`, `pytest==9.2.0`).
- **Critical Compatibility Constraint:** `numpy>=1.26.4,<2.0.0` is strictly required for `torch==2.2.2` on macOS x86_64 (`numpy 2.x` triggers `RuntimeError: Numpy is not available`).

---

## 2. Clean-Install Procedure (Fresh Environment)

```bash
python3.11 -m venv venv
./venv/bin/pip install --upgrade pip
./venv/bin/pip install -r requirements.lock.txt
```

---

## 3. Clean-Run Execution Commands (`run_pipeline.py`)

### 3.1 Deterministic Offline Reproduction (~40 seconds, No Internet Required)
Reconstructs all derived validation metrics, statistical analyses, sensitivity matrices, publication tables, cartographic PNG/PDF figures, pytest verification (`32` tests), and provenance manifests from the SHA-256 checksummed inputs in `data/`:

```bash
./venv/bin/python run_pipeline.py --clean --skip-fetch
```

This executes sequentially with fail-fast subprocess exit checks and UTC structured logging:
1. `evaluate_ml_models.py` $\to$ `data/validation/stratified_reference_protocol.{csv,geojson}`, `outputs/reports/ML_AND_VALIDATION_AUDIT.json`
2. `run_real_data_analysis.py` $\to$ `outputs/reports/REAL_DATA_ANALYSIS.json`, `limitations_register.json`, `outputs/tables/*`
3. `generate_scientific_charts.py` $\to$ `outputs/figures/fig01..fig08.{png,pdf}`
4. `python -m pytest tests/ -v` $\to$ **32/32 tests** across `T1–T10`
5. `jaldrishti.provenance` $\to$ `outputs/manifests/run_manifest.json` & `outputs/manifests/input_checksums.sha256`

### 3.2 Full End-to-End Online Re-Acquisition (~6 minutes, Requires Internet)
Re-queries Overpass API (`fetch_lake_boundary_osm.py`), NASA POWER (`fetch_real_rainfall.py`), and Planetary Computer STAC (`fetch_real_water_areas.py`) before running all offline analytical stages:

```bash
./venv/bin/python run_pipeline.py --clean
```

---

## 4. Known Non-Reproducible Artifact
- **`models/jaldrishti_90plus_precision_model.pt`:** Pre-trained externally in Google Colab (`/content/jaldrishti_high_precision_dataset/dataset.yaml`). Because the original Colab image/mask training corpus is not present in the repository, training from scratch cannot be reproduced locally; however, deterministic evaluation across Moti Jheel `2016–2026` composites is 100% reproducible via `evaluate_ml_models.py` (and supports our scientific decision to demote YOLOv8s-Seg to exploratory status).


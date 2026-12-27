# JalDrishti — Reproducibility Guide (`REPRODUCIBILITY.md`)

## 1. Environment Status (Verified)
- **Configuration File:** `config.yaml` is present at the project root and verified by `tests/test_extended_pipeline.py::test_load_config`.
- **Dependencies:** `requirements.txt` and `./venv` are synchronized (`numpy==1.26.4`, `torch==2.2.2`, `ultralytics==8.4.118`, `pystac-client==0.9.0`, `planetary-computer==1.0.0`, `tifffile`, `fsspec`, `zarr`, `aiohttp`, `pytest==9.2.0`).

---

## 2. Reproduction Commands (Verified in `./venv`)

### 2.1 Run Automated Test Suite (24 Tests)
```bash
./venv/bin/pytest tests/ -v
```

### 2.2 Reproduce Offline ML, Statistical, Chart & PDF Pipelines
Uses cached real satellite composites (`data/processed/moti_jheel_seasonal_composites.npz`) and cached CSVs:
```bash
./venv/bin/python evaluate_ml_models.py
./venv/bin/python run_real_data_analysis.py
./venv/bin/python generate_scientific_charts.py
./venv/bin/python jaldrishti_complete_run.py
./venv/bin/python generate_results_hub.py
```

### 2.3 Re-fetch All External Data & Execute End-to-End (Requires Internet)
```bash
./venv/bin/python fetch_all_real_data_and_run.py
```

---

## 3. Non-Reproducible External Artifact
- **`models/jaldrishti_90plus_precision_model.pt`:** Pre-trained in Google Colab on `/content/jaldrishti_high_precision_dataset/dataset.yaml`; inference and evaluation on Moti Jheel are 100% reproducible locally via `evaluate_ml_models.py`, while training from scratch requires that external dataset.

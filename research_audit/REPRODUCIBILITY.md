# JalDrishti — Reproducibility Audit & Instructions (`REPRODUCIBILITY.md`)

## 1. Environment & Dependency Discrepancies

1. **Missing `config.yaml`:** `jaldrishti/config.py` (`load_config()`) requires `config.yaml` at the project root. **No `.yaml` or `.yml` file exists in the repository.** Any script calling `load_config()` will raise `FileNotFoundError`.
2. **`requirements.txt` vs. Actual `venv`:**
   - **Listed in `requirements.txt` but NOT installed in `./venv`:** `earthengine-api`, `geemap`, `geopandas`, `rasterio`, `pymannkendall`, `statsmodels`, `seaborn`, `plotly`, `folium`, `gpxpy`, `opencv-python-headless`, `pytest`.
   - **Required by `fetch_real_water_areas.py` and `generate_results_hub.py` (installed in `./venv` but MISSING from `requirements.txt`):** `pystac-client`, `planetary-computer`, `tifffile`, `fsspec`, `zarr`, `fpdf2`, `reportlab`, `pypdf`.
   - **NumPy Conflict:** `requirements.txt` specifies `numpy>=1.24.0,<2.0.0`, whereas `./venv` has `numpy==2.4.6`. Importing `torch==2.2.2` emits a NumPy C-API `UserWarning`.
3. **`setup_env.sh` Broken Out-of-the-Box:** `setup_env.sh` runs `pytest tests/ -v`, which fails if `pytest` is not installed, and installs `requirements.txt` without `pystac-client` / `planetary-computer` / `zarr`.

---

## 2. Reproducing Existing Analyses (Verified Commands)

Use the existing `./venv/bin/python` interpreter from `/Users/anika/Downloads/Utkarsh/NCSC`:

### 2.1 Run Unit Tests (Verified: 11/11 Pass)
```bash
./venv/bin/python -m unittest discover tests/ -v
```

### 2.2 Re-run Statistical Analysis on Cached Real Data (Offline-Safe)
Reads `data/raw/moti_jheel_real_areas.csv` and `data/raw/kanpur_real_monsoon_rainfall.csv`, and regenerates `outputs/reports/REAL_DATA_ANALYSIS.json` and `JALDRISHTI_AUDIT_AND_DOCUMENTATION.md`:
```bash
./venv/bin/python run_real_data_analysis.py
```

### 2.3 Re-generate Scientific Charts (Offline-Safe)
```bash
./venv/bin/python generate_scientific_charts.py
./venv/bin/python jaldrishti_complete_run.py
./venv/bin/python generate_results_hub.py
```

### 2.4 Re-fetch Remote Data (Requires Internet Access)
```bash
./venv/bin/python fetch_real_rainfall.py       # NASA POWER API
./venv/bin/python fetch_lake_boundary_osm.py   # OSM Overpass API (falls back to ellipse if 0 elements)
./venv/bin/python fetch_real_water_areas.py    # Microsoft Planetary Computer STAC
```

---

## 3. Non-Reproducible Components
- **YOLOv8s-Seg Training (`models/jaldrishti_90plus_precision_model.pt`):** Trained in Google Colab on `/content/jaldrishti_high_precision_dataset/dataset.yaml`. Neither the dataset nor the Colab training script is in the repository, so exact weights cannot be reproduced locally.
- **Random Forest (`jaldrishti/models/random_forest_classifier.py`):** No training dataset exists.


# JalDrishti — Reproducibility Guide (`REPRODUCIBILITY.md`)

## 1. Environment & Dependency Locks
- **Runtime Platform:** `Python 3.11.3` on `macOS-13.7.7-x86_64` (`./venv/bin/python`).
- **Lockfile:** [`requirements.lock.txt`](file:///Users/anika/Downloads/Utkarsh/NCSC/requirements.lock.txt) (complete `pip freeze`, pinning `numpy==1.26.4`, `pandas==3.0.5`, `scipy==1.17.1`, `scikit-learn==1.9.0`, `shapely==2.1.2`, `pyproj==3.7.2`, `torch==2.2.2`, `ultralytics==8.4.118`, `pytest==9.2.0`).
- **Configuration Hash (`config.yaml`):** `6407b30f6fa15bf9bcd22ada02922d130a82b570e7b474bf2bf0dbe93075d65c`.

---

## 2. Single-Command Clean-Run Orchestrator (`run_pipeline.py`)

### 2.1 Verified Offline Pipeline (~40 s from SHA-256 Checksummed Inputs)
```bash
./venv/bin/python run_pipeline.py --clean --skip-fetch
```
Runs cleanly across 4 stages, cleans derived `outputs/` subdirectories without altering raw inputs, enforces fail-fast exit codes, runs **32/32 `pytest` tests**, and writes `outputs/manifests/run_manifest.json` + `outputs/manifests/input_checksums.sha256`.

### 2.2 Full Live Acquisition + Analysis (~6 min, Requires Internet)
```bash
./venv/bin/python run_pipeline.py --clean
```
Re-runs `fetch_lake_boundary_osm.py`, `fetch_real_rainfall.py`, and `fetch_real_water_areas.py` prior to the offline pipeline.

---

## 3. Standalone QA Verification
```bash
./venv/bin/pytest tests/ -v
```
All 32 tests pass (`test_research_qa.py`, `test_extended_pipeline.py`, `test_ground_truth.py`, `test_spectral_indices.py`, `test_statistics.py`).

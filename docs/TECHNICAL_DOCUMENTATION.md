# JalDrishti — Technical Overview Index (`TECHNICAL_DOCUMENTATION.md`)

> See the dedicated Module M specification suite in `docs/` for complete peer-review methodology, schemas, statistical proofs, limitations, and provenance hashes.

- **Architecture & Pipeline Runner:** [`run_pipeline.py`](file:///Users/anika/Downloads/Utkarsh/NCSC/run_pipeline.py) orchestrates configuration validation (`config.yaml`), UTM Zone 44N (`EPSG:32644`) mask generation (`jaldrishti/spatial.py`), multi-sensor STAC/POWER ingestion (`fetch_real_rainfall.py`, `fetch_real_water_areas.py`), validation & ML benchmarking (`evaluate_ml_models.py`), statistical inference (`run_real_data_analysis.py`), 300 DPI cartographic figures (`generate_scientific_charts.py`), 32-test verification (`tests/`), and cryptographic provenance logging (`jaldrishti/provenance.py`).
- **Complete Module M Guides:**
  1. [METHODOLOGY.md](file:///Users/anika/Downloads/Utkarsh/NCSC/docs/METHODOLOGY.md)
  2. [STATISTICAL_METHODS.md](file:///Users/anika/Downloads/Utkarsh/NCSC/docs/STATISTICAL_METHODS.md)
  3. [DATA_DICTIONARY.md](file:///Users/anika/Downloads/Utkarsh/NCSC/docs/DATA_DICTIONARY.md)
  4. [DATA_PROVENANCE.md](file:///Users/anika/Downloads/Utkarsh/NCSC/docs/DATA_PROVENANCE.md)
  5. [VALIDATION_PROTOCOL.md](file:///Users/anika/Downloads/Utkarsh/NCSC/docs/VALIDATION_PROTOCOL.md)
  6. [LIMITATIONS.md](file:///Users/anika/Downloads/Utkarsh/NCSC/docs/LIMITATIONS.md)
  7. [REPRODUCIBILITY.md](file:///Users/anika/Downloads/Utkarsh/NCSC/docs/REPRODUCIBILITY.md)

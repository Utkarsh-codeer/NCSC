# JalDrishti — System Architecture & Data Flow (`ARCHITECTURE.md`)

## 1. Documented vs. Actual Architecture

- **Documented (`README.md`, `docs/TECHNICAL_DOCUMENTATION.md`):** Claims a 5-stage pipeline powered by Google Earth Engine (`gee/*.js`), `config.yaml`, Multi-Spectral Random Forest, and YOLOv8-Seg shoreline segmentation.
- **Actual Codebase:** A collection of standalone root-level Python scripts (`fetch_*.py`, `run_real_data_analysis.py`, `generate_*.py`, `jaldrishti_complete_run.py`) that ingest data via **Microsoft Planetary Computer STAC**, **NASA POWER REST API**, and **OSM Overpass API**, call statistical helpers in `jaldrishti/statistics/`, and emit Markdown/JSON/PNG/PDF artifacts into `outputs/`, `FINAL_SUBMISSION_PACKAGE/`, and `RESULTS/`.

---

## 2. Actual Implemented Architecture (Mermaid)

```mermaid
flowchart TD
    subgraph External_APIs["External Data Providers (Implemented)"]
        PC["Microsoft Planetary Computer STAC<br/>(Sentinel-2 L2A: B03, B08)"]
        NASA["NASA POWER API<br/>(MERRA-2 PRECTOTCORR)"]
        OSM["OSM Overpass API<br/>(0 elements -> Ellipse Fallback)"]
    end

    subgraph Ingestion["Root Ingestion Scripts"]
        FWA["fetch_real_water_areas.py<br/>(NDWI > 0.0 over 3x3 km bbox)"]
        FRR["fetch_real_rainfall.py<br/>(JJAS totals + 2026 mean)"]
        FLB["fetch_lake_boundary_osm.py<br/>(60-pt synthetic ellipse GPX)"]
    end

    subgraph Raw_Storage["Local Data Storage (data/)"]
        CSV_W["data/raw/moti_jheel_real_areas.csv"]
        CSV_R["data/raw/kanpur_real_monsoon_rainfall.csv"]
        GPX["data/ground_truth/moti_jheel_perimeter.gpx"]
        MASKS["data/ndwi_masks/*.png (11 masks)"]
        IKS["data/interviews/iks_interviews.csv (template)"]
    end

    subgraph Analysis["Analysis & Core Package (jaldrishti/)"]
        RRA["run_real_data_analysis.py<br/>(Excludes 2026-06 flood, extrapolates 2026)"]
        MK["jaldrishti/statistics/mann_kendall.py"]
        SS["jaldrishti/statistics/sens_slope.py"]
        RC["jaldrishti/statistics/rainfall_correlation.py"]
        FP["jaldrishti/statistics/future_projections.py"]
    end

    subgraph Dead_Unwired["Unwired / Dead / Standalone Components"]
        CFG["jaldrishti/config.py (missing config.yaml)"]
        CM["jaldrishti/preprocessing/cloud_mask.py"]
        RF["jaldrishti/models/random_forest_classifier.py"]
        YOLO["models/jaldrishti_90plus_precision_model.pt<br/>(YOLOv8s-Seg Colab weights; print-only check)"]
    end

    subgraph Outputs["Generated Outputs"]
        OUT_R["outputs/reports/REAL_DATA_ANALYSIS.json"]
        OUT_C["outputs/charts/*.png"]
        FSP["FINAL_SUBMISSION_PACKAGE/"]
        RES["RESULTS/ (Master PDF, PDFs, Charts, Docs)"]
    end

    PC --> FWA --> CSV_W & MASKS
    NASA --> FRR --> CSV_R
    OSM --> FLB --> GPX

    CSV_W & CSV_R --> RRA
    RRA --> MK & SS & RC & FP
    MK & SS & RC & FP --> OUT_R
    CSV_W & CSV_R --> OUT_C & FSP & RES
    IKS -. "Hardcoded in chart script" .-> OUT_C
```

---

## 3. Component Responsibilities

| Layer | Component | Responsibility |
| :--- | :--- | :--- |
| **Ingestion** | `fetch_real_water_areas.py` | Queries STAC, streams `B03`/`B08` via `zarr`/`tifffile`, thresholds `NDWI > 0.0`, counts pixels $\times 100\text{ m}^2$. |
| **Ingestion** | `fetch_real_rainfall.py` | Fetches monthly `PRECTOTCORR` (2016–2025), computes JJAS totals, imputes 2026 mean. |
| **Ingestion** | `fetch_lake_boundary_osm.py` | Queries Overpass; generates 60-point ellipse GPX on 0-result fallback. |
| **Statistics** | `jaldrishti/statistics/*` | Computes Mann-Kendall, Sen's slope, Pearson/Spearman correlation, OLS projections. |
| **Reporting** | `run_real_data_analysis.py`, `jaldrishti_complete_run.py`, `generate_results_hub.py` | Orchestrates statistical runs, generates 300 DPI Matplotlib figures, Markdown dossiers, and PDFs. |
| **Validation** | `jaldrishti/validation/ground_truth.py`, `tests/` | Projects GPX to UTM (`EPSG:32644`) and runs 11 unit tests. |


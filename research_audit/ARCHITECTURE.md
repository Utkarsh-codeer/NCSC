# JalDrishti — Production System Architecture (`ARCHITECTURE.md`)

```mermaid
flowchart TD
    CFG["config.yaml + jaldrishti/config.py"] --> OSM & MET & S2 & ML & STAT

    subgraph External_APIs["External Data Providers"]
        API_OSM["OSM Overpass API<br/>(ways 33099232, 33099233)"]
        API_NASA["NASA POWER MERRA-2<br/>(PRECTOTCORR, T2M, RH2M)"]
        API_PC["Planetary Computer STAC<br/>(Sentinel-2 L2A, Landsat C2 L2, JRC GSW)"]
    end

    subgraph Acquisition["Data Acquisition & Preprocessing"]
        OSM["fetch_lake_boundary_osm.py"]
        MET["fetch_real_rainfall.py"]
        S2["fetch_real_water_areas.py<br/>(PB>=04.00 harmonize + SCL mask + Polygon clip)"]
    end

    API_OSM --> OSM --> GJ["data/ground_truth/moti_jheel_osm_boundary.geojson + .gpx"]
    API_NASA --> MET --> MCSV["data/raw/kanpur_real_monsoon_rainfall.csv"]
    API_PC --> S2
    GJ --> S2
    S2 --> SCSV["data/raw/moti_jheel_real_areas.csv"]
    S2 --> NPZ["data/processed/moti_jheel_seasonal_composites.npz"]
    S2 --> XVAL["data/processed/cross_sensor_validation.json"]

    subgraph Modeling_Stats["ML Evaluation & Statistical Causality"]
        ML["evaluate_ml_models.py<br/>(6-band RF Holdout + YOLOv8s-Seg Moti Jheel Eval)"]
        STAT["run_real_data_analysis.py<br/>(Hamed-Rao MK, Seasonal MK, Pettitt, Sen, Multi-Climate OLS)"]
    end

    NPZ --> ML --> MLJSON["outputs/reports/ML_EVALUATION.json"]
    SCSV & MCSV & XVAL & MLJSON --> STAT --> ANJSON["outputs/reports/REAL_DATA_ANALYSIS.json"]

    subgraph Reporting["Charts, Dossiers & Verification"]
        CHARTS["generate_scientific_charts.py + jaldrishti_complete_run.py + generate_results_hub.py"]
        TESTS["tests/ (24 pytest tests)"]
    end

    ANJSON --> CHARTS --> OUT["outputs/, FINAL_SUBMISSION_PACKAGE/, RESULTS/"]
```

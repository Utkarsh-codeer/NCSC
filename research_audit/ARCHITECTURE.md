# JalDrishti — Production System Architecture (`ARCHITECTURE.md`)

```mermaid
flowchart TD
    CFG["config.yaml + jaldrishti/config.py"] --> SP & MET & S2 & ML & STAT & ORCH["run_pipeline.py + provenance.py"]

    subgraph External_APIs["External Data Providers"]
        API_OSM["OSM Overpass API<br/>(ways 33099232, 33099233)"]
        API_NASA["NASA POWER MERRA-2<br/>(PRECTOTCORR, T2M, RH2M)"]
        API_PC["Planetary Computer STAC<br/>(S2 L2A, S1 SAR RTC, L8/9 C2 L2, JRC GSW, WorldCover, IO LULC)"]
    end

    subgraph Acquisition["Spatial Integrity & Multi-Sensor Ingestion"]
        OSM["fetch_lake_boundary_osm.py"]
        SP["jaldrishti/spatial.py<br/>(EPSG:32644 + disjoint masks)"]
        MET["fetch_real_rainfall.py"]
        S2["fetch_real_water_areas.py<br/>(PB>=04.00 + SCL + distinct dates)"]
    end

    API_OSM --> OSM --> GJ["data/ground_truth/moti_jheel_osm_boundary.geojson + .gpx"]
    GJ --> SP --> S2
    API_NASA --> MET --> MCSV["data/raw/kanpur_real_monsoon_rainfall.csv"]
    API_PC --> S2
    S2 --> INV["data/interim/sentinel2_acquisition_inventory.json"]
    S2 --> SCSV["data/raw/moti_jheel_real_areas.csv"]
    S2 --> NPZ["data/processed/moti_jheel_seasonal_composites.npz"]
    S2 --> REFS["data/processed/independent_reference_layers.npz + cross_sensor_validation.json"]

    subgraph Validation_Stats["Validation, ML & Statistical Rigor"]
        ML["evaluate_ml_models.py<br/>(RF WorldCover 20->21, IO/S1 checks, YOLO demotion, 300-pt protocol)"]
        STAT["run_real_data_analysis.py<br/>(MK, Hamed-Rao, Seasonal MK, Sen CI, Pettitt, Holm, Sensitivity, OLS)"]
    end

    NPZ & REFS --> ML --> MLJSON["outputs/reports/ML_AND_VALIDATION_AUDIT.json + data/validation/*"]
    SCSV & MCSV & REFS & MLJSON --> STAT --> ANJSON["outputs/reports/REAL_DATA_ANALYSIS.json + outputs/tables/*"]

    subgraph Figures_QA["Cartography, Tests & Provenance"]
        CHARTS["generate_scientific_charts.py (fig01..fig08 PNG+PDF)"]
        TESTS["pytest tests/ -v (32 tests T1-T10)"]
        MAN["outputs/manifests/run_manifest.json + input_checksums.sha256"]
    end

    ANJSON & MLJSON & INV & REFS --> CHARTS
    ORCH --> TESTS --> MAN
```

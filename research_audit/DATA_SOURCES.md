# JalDrishti — Environmental Data Sources Inventory (`DATA_SOURCES.md`)

Every dataset and API referenced in the repository or documentation was audited against actual code and files on disk.

---

## 1. Implemented Data Sources

### 1.1 ESA Copernicus Sentinel-2 MSI Level-2A (via Microsoft Planetary Computer)
- **Status:** `IMPLEMENTED AND VERIFIED`
- **Code Reference:** `fetch_real_water_areas.py` (lines 1–281)
- **API / Access Mechanism:** STAC API (`https://planetarycomputer.microsoft.com/api/stac/v1`, collection `sentinel-2-l2a`) using `pystac-client` and `planetary-computer` SAS token signing, streamed via `fsspec` + `tifffile` + `zarr` HTTP byte-range requests.
- **Data Type:** Bottom-of-Atmosphere (BOA) surface reflectance, Cloud-Optimized GeoTIFF (uint16 scaled reflectance).
- **Spatial Resolution:** $10\text{ m} \times 10\text{ m}$ ($100\text{ m}^2/\text{pixel}$).
- **Temporal Resolution:** 1 scene selected per year (2016–2026); 10 scenes in November (`2016-11-28` to `2025-11-28`), 1 scene in June (`2026-06-24`).
- **Geographic Coverage:** Bounding box `[80.2991, 26.4641, 80.3291, 26.4881]` (WGS84), mapped to UTM Zone 44N (`EPSG:32644`) tile `T44RMQ`.
- **Bands Used:** `B03` (Green, $560\text{ nm}$), `B08` (NIR, $842\text{ nm}$). Other Sentinel-2 bands (`B02`, `B04`, `B11`, `B12`, `QA60`, `SCL`) are **not fetched**.
- **Preprocessing Applied:** Scene-level cloud filter (`eo:cloud_cover < 25%`, fallback `< 40%`), pixel index slicing using hardcoded tile origin `(399960.0, 3000000.0)`.
- **Limitations:** No pixel-level cloud/shadow masking applied; no lake-boundary polygon clipping applied; 2026 scene is early-monsoon (`14.37%` cloud, `172,000 m²`) and excluded in downstream analysis.
- **Stored Outputs:** `data/raw/moti_jheel_real_areas.csv`, `data/raw/moti_jheel_real_areas.json`, `data/ndwi_masks/moti_jheel_ndwi_*.png` (11 files).

### 1.2 NASA POWER Meteorological Reanalysis (MERRA-2 / GMAO)
- **Status:** `IMPLEMENTED AND VERIFIED`
- **Code Reference:** `fetch_real_rainfall.py` (lines 1–132)
- **API / Access Mechanism:** NASA POWER REST API (`https://power.larc.nasa.gov/api/temporal/monthly/point`, `community=RE`, `format=JSON`).
- **Data Type:** Gridded bias-corrected satellite/gauge reanalysis precipitation (`PRECTOTCORR`, $\text{mm/day}$).
- **Spatial Resolution:** Point query at $(26.4761^\circ\text{N}, 80.3141^\circ\text{E})$ on the underlying MERRA-2 grid ($\sim 0.5^\circ \times 0.625^\circ$, i.e., $\sim 50\text{–}60\text{ km}$).
- **Temporal Resolution:** Monthly averages aggregated to JJAS (June–September) seasonal totals ($\text{mm}$).
- **Observation Period:** 2016–2025 measured; 2026 (`818.79 mm`) imputed as the 2016–2025 mean.
- **Limitations:** Coarse grid resolution (~50 km) represents regional Kanpur rainfall rather than localized micro-catchment gauges; 2026 is not measured.
- **Stored Outputs:** `data/raw/kanpur_real_monsoon_rainfall.csv`, `data/raw/kanpur_real_monsoon_rainfall.json`.

### 1.3 OpenStreetMap (Overpass API) & Synthetic Ellipse Fallback
- **Status:** `PARTIALLY IMPLEMENTED` (API queried, 0 elements returned; fallback active)
- **Code Reference:** `fetch_lake_boundary_osm.py` (lines 1–284)
- **API / Access Mechanism:** `https://overpass-api.de/api/interpreter` querying `natural=water`, `water=lake`, `water=reservoir` within $800\text{ m}$ of $(26.4761^\circ\text{N}, 80.3141^\circ\text{E})$.
- **Actual Stored Result:** `data/ground_truth/moti_jheel_osm_data.json` explicitly records `"source": "Satellite-geometry fallback"` and `"osm_elements_found": 0`. The resulting GPX (`data/ground_truth/moti_jheel_perimeter.gpx`) is a synthetic 60-point ellipse (`600 m × 105 m`, bearing $45^\circ$, UTM area `49,156.08 m²`).
- **Discrepancy Note:** Multiple report JSONs (`REAL_DATA_ANALYSIS.json`, `FULL_STATISTICAL_RESULTS.json`) and `JALDRISHTI_AUDIT_AND_DOCUMENTATION.md` erroneously state `"OpenStreetMap Overpass API (13-node polygon)"`.

### 1.4 Community / IKS Interviews Dataset
- **Status:** `PARTIALLY IMPLEMENTED` (template/unverified data)
- **File Reference:** `data/interviews/iks_interviews.csv` (10 rows, `RESP_01`–`RESP_10`), `data/raw/community_interviews_template.csv`.
- **Audit Finding:** `JALDRISHTI_AUDIT_AND_DOCUMENTATION.md` (line 368) explicitly marks this as `"Template / to be replaced with real interviews"`. No consent logs or audio/text transcripts exist in `data/interviews/`.

### 1.5 Auxiliary External CV Dataset (Training Script Only)
- **Status:** `PARTIALLY IMPLEMENTED` (downloader script exists; dataset not stored in repo)
- **Code Reference:** `jaldrishti/models/download_github_water_dataset.py` referencing `https://github.com/radekszostak/sentinel-river-segmentation-dataset`.

---

## 2. Datasets Explicitly Investigated and NOT FOUND

| Dataset / Variable | Status | Notes |
| :--- | :--- | :--- |
| **Google Earth Engine (GEE)** | `NOT FOUND` | `gee/` directory missing; `earthengine-api` and `geemap` not installed in `venv` and not imported in any `.py` file. |
| **Landsat (5/7/8/9)** | `NOT FOUND` | Mentioned in `README.md` only; no code or data. |
| **JRC Global Surface Water** | `NOT FOUND` | No references or ingestion code. |
| **IMD Gridded Rainfall** | `NOT FOUND` | Mentioned in docstrings (`rainfall_correlation.py`, `data/raw/README.md`), but replaced in practice by NASA POWER MERRA-2. |
| **Temperature / Humidity** | `NOT FOUND` | Only `PRECTOTCORR` (precipitation) is fetched from NASA POWER. |
| **NDVI / NDBI / LULC** | `NOT FOUND` | Only `NDWI` (and unused `MNDWI`, `AWEI_sh` functions) exist. |
| **Field GPS Perimeter (`ground_truth`)** | `NOT FOUND` | `data/raw/ground_truth_sample.gpx` is a sample template; `moti_jheel_perimeter.gpx` is a synthetic ellipse. |


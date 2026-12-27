# JalDrishti — Environmental Data Sources Inventory (`DATA_SOURCES.md`)

---

## 1. Verified Implemented Data Sources

### 1.1 ESA Copernicus Sentinel-2 MSI Level-2A (Microsoft Planetary Computer STAC)
- **Status:** `IMPLEMENTED AND VERIFIED`
- **Code:** `fetch_real_water_areas.py`
- **Access:** `https://planetarycomputer.microsoft.com/api/stac/v1`, collection `sentinel-2-l2a` via `pystac-client` + `planetary-computer` + `fsspec`/`tifffile`/`zarr`.
- **Bands:** `B02` (490 nm, 10 m), `B03` (560 nm, 10 m), `B04` (665 nm, 10 m), `B08` (842 nm, 10 m), `B11` (1610 nm, 20 m resampled to 10 m), `B12` (2190 nm, 20 m resampled to 10 m), `SCL` (20 m resampled to 10 m).
- **Period & Composites:** 2016–2026, Pre-Monsoon (MAM) and Post-Monsoon (OND), 2 clear scenes per composite (44 scenes total), harmonized across ESA Processing Baseline `< 04.00` and $\ge 04.00$ (`-0.1` offset).
- **Outputs:** `data/raw/moti_jheel_real_areas.csv`, `data/raw/moti_jheel_real_areas.json`, `data/processed/moti_jheel_seasonal_composites.npz`, `data/ndwi_masks/moti_jheel_post_*.png`.

### 1.2 USGS Landsat Collection 2 Level-2 (Microsoft Planetary Computer STAC)
- **Status:** `IMPLEMENTED AND VERIFIED`
- **Code:** `fetch_real_water_areas.py` (`evaluate_jrc_and_landsat`)
- **Bands & Masking:** `green`, `nir08`, `swir16` (`DN * 0.0000275 - 0.2`) + `qa_pixel` (CFMask bits 1–4 cleared), mapped onto the 10 m UTM grid for post-monsoon 2022–2026 (`LC08`, `LC09`, and `LE07` in 2023).
- **Output:** `data/processed/cross_sensor_validation.json`.

### 1.3 JRC Global Surface Water (`jrc-gsw`)
- **Status:** `IMPLEMENTED AND VERIFIED`
- **Code:** `fetch_real_water_areas.py` (`evaluate_jrc_and_landsat`)
- **Tile:** `80E_30Nv1_3_2020` (`occurrence`, `seasonality`, `recurrence`, `extent`).
- **Observed Metrics in OSM Basin:** `basin_extent_m2 = 23,200.0`, `basin_permanent_occ50_m2 = 5,600.0`, `basin_max_occurrence_pct = 65%`, `basin_max_seasonality_months = 12`.

### 1.4 NASA POWER Meteorological Reanalysis (MERRA-2 / GMAO)
- **Status:** `IMPLEMENTED AND VERIFIED`
- **Code:** `fetch_real_rainfall.py`
- **Parameters:** `PRECTOTCORR` (mm/day $\to$ mm/month & JJAS totals), `T2M`, `T2M_MAX`, `T2M_MIN` (°C), `RH2M` (%) at $(26.4761^\circ\text{N}, 80.3141^\circ\text{E})$ for **2016–2026** (all 11 JJAS seasons measured; 2026 JJAS = `1,113.65 mm`).
- **Outputs:** `data/raw/kanpur_real_monsoon_rainfall.csv`, `data/raw/kanpur_real_monsoon_rainfall.json`.

### 1.5 OpenStreetMap Overpass API (Twin Reservoir Polygons)
- **Status:** `IMPLEMENTED AND VERIFIED`
- **Code:** `fetch_lake_boundary_osm.py`
- **Features:** `way 33099232` (South compartment, 6 nodes, `26,527.6 m²`) and `way 33099233` (North compartment, 13 nodes, `27,893.3 m²`); combined `54,420.95 m²`.
- **Outputs:** `data/ground_truth/moti_jheel_osm_boundary.geojson`, `data/ground_truth/moti_jheel_perimeter.gpx`, `data/ground_truth/moti_jheel_osm_data.json`.

---

## 2. Unverified / Missing Data Sources
- **Physical Field DGPS Survey & Water Depth/Quality:** `NOT FOUND` (physical fieldwork required).
- **Primary IKS Community Interviews:** `PARTIALLY IMPLEMENTED` (`data/interviews/iks_interviews.csv` is template data without `consent_records.md`; flagged as `verified_field_data: false`).
- **Google Earth Engine / IMD Paid Gridded Datasets:** `NOT FOUND` (replaced operationally by Planetary Computer STAC and NASA POWER).

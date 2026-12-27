# JalDrishti — Environmental Data Sources Inventory (`DATA_SOURCES.md`)

---

## 1. Verified Implemented Datasets (`run_manifest.json` & `cross_sensor_validation.json`)

### 1.1 ESA Copernicus Sentinel-2 MSI Level-2A (Microsoft Planetary Computer STAC)
- **Status:** `IMPLEMENTED AND VERIFIED`
- **Code & Output:** `fetch_real_water_areas.py` $\to$ `data/interim/sentinel2_acquisition_inventory.json`, `data/raw/moti_jheel_real_areas.csv`, `data/processed/moti_jheel_seasonal_composites.npz`.
- **Sampling:** `418` candidate products queried across `2016–2026`; deduplicated by sensing date to **`44` distinct-date scenes** (`2` pre-monsoon MAM + `2` post-monsoon OND per year, including `S2A`, `S2B`, and `S2C` sensors), `aoi_clear_fraction = 1.0`.
- **Bands & Processing:** `B02, B03, B04, B08` (10 m) and `B11, B12, SCL` (20 m) co-registered to `(108, 66)` `EPSG:32644` 10 m grid; ESA PB `>= 04.00` `-0.1` offset harmonized; `SCL` `[0,1,3,8,9,10,11]` excluded.

### 1.2 USGS Landsat 8 & 9 Collection 2 Level-2 (`landsat-c2-l2`)
- **Status:** `IMPLEMENTED AND VERIFIED`
- **Filter:** Strictly `platform in ['landsat-8', 'landsat-9']` (SLC-off `LE07` excluded), `QA_PIXEL` bits 1–4 masked, scaled `DN * 0.0000275 - 0.2`.
- **Scenes Logged (`2022–2026` OND):** `LC08_L2SP_144042_20221202_02_T1` (`44,800 m²`), `LC09_L2SP_144042_20231026_02_T1` (`48,100 m²`), `LC09_L2SP_144042_20241113_02_T1` (`47,800 m²`), `LC09_L2SP_144042_20251015_02_T1` (`46,000 m²`), `LC08_L2SP_144042_20261026_02_T1` (`37,600 m²`).

### 1.3 Copernicus Sentinel-1 C-Band SAR RTC (`sentinel-1-rtc`)
- **Status:** `IMPLEMENTED AND VERIFIED`
- **Coverage:** `2016–2026` OND (2 scenes per year, `VV` & `VH` linear gamma0 $\to$ dB, `VV < -16 dB` open-water threshold). Confirms South compartment jump (`0–2,200 m²` in `2018–2021` $\to$ `12,500 m²` in `2022` and `9,200–11,600 m²` in `2023–2026`).

### 1.4 Global Land-Cover & Water Corroboration Products
- **JRC Global Surface Water v1.3 (`jrc-gsw`, `80E_30Nv1_3_2020`, `1984–2020`):** `basin_extent_m2 = 23,200.0`, `buf10_extent_m2 = 25,100.0`, `basin_permanent_occ50_m2 = 5,600.0`, `max_occurrence = 65%`.
- **ESA WorldCover 10 m (`N24E078`):** `2020 v100` (`basin = 26,400 m², buf10 = 29,000 m²`) and `2021 v200` (`basin = 20,200 m², buf10 = 20,800 m²`).
- **Impact Observatory / Esri Annual LULC 10 m (`44R-2017`..`44R-2023`):** `2017: 25,500`, `2018: 30,500`, `2019: 26,200`, `2020: 29,000`, `2021: 24,800`, `2022: 38,400`, `2023: 50,300 m²` inside basin (`buf10 = 27,300 -> 56,600 m²`).

### 1.5 NASA POWER MERRA-2 Reanalysis (`fetch_real_rainfall.py`)
- **Status:** `IMPLEMENTED AND VERIFIED`
- **Variables:** `PRECTOTCORR` aggregated into `JJAS`, `JAS`, `ON`, and `Dec(t-1)–Nov(t) HydroYear`, plus `T2M`, `T2M_MAX`, `T2M_MIN`, `RH2M` (`2015–2026` daily fetch -> all `11` study years `2016–2026` measured).

### 1.6 OpenStreetMap Overpass API (`fetch_lake_boundary_osm.py`)
- **Status:** `IMPLEMENTED AND VERIFIED` (`© OpenStreetMap contributors`, **ODbL 1.0**).
- **Polygons (`EPSG:32644`):** `way 33099232` (`26,527.62 m²`) + `way 33099233` (`27,893.33 m²`) = `54,420.95 m²`.

---

## 2. Missing / Unverified Sources
- **Physical DGPS Perimeter, Bathymetry & Water-Quality Sampling:** `NOT FOUND`.
- **Blind Human Visual Photo-Interpretation Labels:** `PARTIALLY IMPLEMENTED` (protocol `n = 300` ready; analyst labels pending).
- **Primary Social / IKS Records:** Excluded (`LIM-08`).

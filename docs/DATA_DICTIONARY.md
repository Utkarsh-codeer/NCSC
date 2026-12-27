# Data Dictionary (`DATA_DICTIONARY.md`)

Complete schema definition for every tabular, vector, raster-cube, and JSON artifact in the JalDrishti production repository.

---

## 1. Vector Boundary (`data/ground_truth/moti_jheel_osm_boundary.geojson`)

CRS: `EPSG:4326` (WGS84), derived from OSM Overpass API ways `33099232` and `33099233` (area metrics calculated after projection to `EPSG:32644`).

| Feature `compartment` | Description | Vector Area (`m²`, `EPSG:32644`) | Gridded Px (`100 m²`) |
| :--- | :--- | ---: | ---: |
| `south_compartment` | OSM `way 33099232` closed polygon | `26,527.62` | `266` |
| `north_compartment` | OSM `way 33099233` closed polygon | `27,893.33` | `283` |
| `combined_basin` | Geometric union of South + North | `54,420.95` | `549` |
| `shoreline_buffer_10m` | Basin union buffered by `10.0 m` | `70,635.47` | `710` |
| `riparian_ring_250m` | `buffer(250 m) - buffer(10 m)` (strictly disjoint) | `513,935.48` | `5,133` |

---

## 2. Sentinel-2 Acquisition Inventory (`data/interim/sentinel2_acquisition_inventory.csv`)

One row per candidate Sentinel-2 L2A STAC item queried across `2016–2026` (`418` candidate rows total, `44` accepted).

| Column | Type | Units | Description |
| :--- | :--- | :--- | :--- |
| `year`, `season` | `int`, `str` | `—` | Observation year (`2016–2026`) and season (`pre_monsoon` / `post_monsoon`) |
| `scene_id` | `str` | `—` | Full Planetary Computer STAC item ID |
| `sensing_date` | `str` | `YYYY-MM-DD` | UTC acquisition date used for same-day deduplication |
| `processing_baseline` | `str` | `—` | ESA L2A Processing Baseline (`02.xx` vs `04.xx` / `05.xx`) |
| `eo_cloud_cover` | `float` | `%` | Full-tile STAC cloud cover metadata |
| `b03_scale`, `b03_offset` | `float` | `reflectance` | Multiplicative scale (`0.0001`) and additive offset (`0.0` or `-0.1`) |
| `epsg` | `int/null` | `—` | Source item EPSG code when present in STAC properties |
| `aoi_clear_fraction` | `float` | `[0, 1]` | Fraction of `710` `buf10` pixels with valid clear SCL classes |
| `aoi_valid_pixels`, `aoi_total_pixels` | `int` | `pixels` | Valid vs total pixels inside `buf10` (`710` max) |
| `scl_histogram_aoi` | `str (JSON)` | `px count` | Histogram of SCL classes across `buf10` |
| `accepted` | `bool` | `—` | `True` if selected into the 2-scene seasonal median composite |
| `rejection_reason` | `str/null` | `—` | Reason skipped (`duplicate_sensing_date`, `max_scenes_reached`, `cloudy`, etc.) |

---

## 3. Seasonal Surface-Water Series (`data/raw/moti_jheel_real_areas.csv`)

22 rows (`2016–2026 × {pre_monsoon, post_monsoon}`). Primary outputs in `m²` (`1 px = 100 m²` in `EPSG:32644`).

| Column | Units | Description |
| :--- | :--- | :--- |
| `year`, `season` | `yr`, `str` | Year (`2016–2026`) and seasonal window (`MAM` / `OND`) |
| `n_distinct_dates` | `count` | Number of unique sensing dates composited (`2` for every season) |
| `low_scene_count_flag` | `bool` | `True` if `< 2` clear distinct dates available (`False` everywhere) |
| `scene_dates`, `scene_ids` | `semicolon list` | Exact composited dates and Sentinel-2 product IDs |
| `mean_cloud_pct`, `aoi_clear_fraction` | `%`, `[0, 1]` | Mean tile cloud cover and fraction of valid pixels over AOI (`1.0` everywhere) |
| `basin_ndwi_m2`, `basin_mndwi_m2`, `basin_awei_m2` | `m²` | Index `> 0.0` area inside strict `basin_mask` (`549 px`) |
| `buf10_ndwi_m2`, `buf10_mndwi_m2`, `buf10_awei_m2` | `m²` | Index `> 0.0` area inside `basin_buf_mask` (`710 px`; **`buf10_awei_m2` is primary**) |
| `south_awei_m2`, `north_awei_m2` | `m²` | Compartment-disaggregated `AWEI_sh > 0.0` water area |
| `south_mndwi_m2`, `north_mndwi_m2` | `m²` | Compartment-disaggregated `MNDWI > 0.0` water area |
| `buf10_awei_edge_unc_rss_m2` | `m²` | Shoreline mixed-pixel RSS uncertainty ($50\sqrt{N_{\text{edge}}}$) |
| `buf10_awei_edge_unc_bound_m2` | `m²` | Coherent worst-case shoreline error bound ($50 N_{\text{edge}}$) |
| `basin_awei_edge_unc_rss_m2` | `m²` | RSS mixed-pixel uncertainty inside unbuffered basin |
| `riparian_mean_ndvi`, `riparian_veg_pct` | `index`, `%` | Mean `NDVI` and % pixels with `NDVI > 0.25` inside disjoint `250 m` ring |
| `riparian_mean_ndbi`, `riparian_built_pct` | `index`, `%` | Mean `NDBI` and % pixels with `NDBI > 0.0` inside disjoint `250 m` ring |
| `awei_thresh_{m010,m005,p000,p005,p010}` | `m²` | `buf10` water area across `AWEI_sh > {-0.10, -0.05, 0.00, +0.05, +0.10}` |

---

## 4. Meteorology Series (`data/raw/kanpur_real_monsoon_rainfall.csv`)

Source: NASA POWER MERRA-2 daily API at `(26.4761°N, 80.3141°E)`. Note hydrologic year runs `Dec(t-1) – Nov(t)`.

| Column | Units | Description |
| :--- | :--- | :--- |
| `year` | `yr` | Target hydrological year (`2016–2026`; `2015` used for Dec 2015 baseline) |
| `jjas_rainfall_mm` | `mm` | Cumulative June–September SW monsoon precipitation (`PRECTOTCORR`) |
| `jas_rainfall_mm` | `mm` | Cumulative July–September peak monsoon precipitation |
| `on_post_trans_mm` | `mm` | Cumulative October–November post-monsoon transition precipitation |
| `hydro_year_rainfall_mm` | `mm` | Total Dec(`t-1`)–Nov(`t`) hydrologic-year precipitation |
| `pre_monsoon_temp_c`, `jjas_temp_c`, `post_monsoon_temp_c` | `°C` | Seasonal mean 2 m air temperature (`T2M`) |
| `jjas_tmax_c`, `jjas_tmin_c` | `°C` | Monsoon mean daily maximum and minimum 2 m temperature (`T2M_MAX`, `T2M_MIN`) |
| `pre_monsoon_rh_pct`, `jjas_rh_pct`, `post_monsoon_rh_pct` | `%` | Seasonal mean 2 m relative humidity (`RH2M`) |

---

## 5. Binary Data Cubes (`.npz`) & Reference Protocol

### 5.1 `data/processed/moti_jheel_seasonal_composites.npz`
Contains `utm_crs` (`EPSG:32644`), `xs_utm` (`66,`), `ys_utm` (`108,`), canonical boolean masks (`south_mask`, `north_mask`, `basin_mask`, `basin_buf_mask`, `riparian_ring_mask`), and for every `{year}_{season}`:
- `*_bands`: `(6, 108, 66)` `float32` stack (`[B02, B03, B04, B08, B11, B12]` harmonized `[0, 1]` BOA reflectance)
- `*_valid_obs`: `(108, 66)` valid clear-scene count (`0..2` per season)

### 5.2 `data/processed/independent_reference_layers.npz`
Contains `jrc_occurrence`, `jrc_extent`, `worldcover_2020`, `worldcover_2021`, `io_lulc_{2017..2023}`, `landsat_{2022..2026}_bands` (`[green, nir08, swir16]`), `s1_{2016..2026}_vv_db`, and `s1_{2016..2026}_vh_db` — all co-registered onto the exact `(108, 66)` UTM 44N grid.

### 5.3 `data/validation/stratified_reference_protocol.csv`
`300` stratified points (`75` per stratum across `south_compartment_interior`, `north_compartment_interior`, `shoreline_10m_edge_buffer`, `riparian_250m_ring`). Columns: `sample_id, stratum, grid_row, grid_col, easting_utm44n, northing_utm44n, lon_wgs84, lat_wgs84, human_reference_label, reference_imagery_source, reference_date, spatial_uncertainty_m, notes`.

---

## 6. Primary Reports, Tables & Manifests (`outputs/`)

- **`outputs/tables/table1_annual_seasonal_water_areas.csv`** & **`table2_statistical_trends_and_sensitivity.csv`**: Publication-ready summaries of `2016–2026` seasonal water areas, uncertainty, meteorology, Mann-Kendall, Hamed-Rao, conservative p-values, and Holm-Bonferroni adjusted p-values.
- **`outputs/reports/REAL_DATA_ANALYSIS.json`**: Authoritative analytical output (`site`, `post_monsoon_series`, `pre_monsoon_series`, `meteorology_series`, trend/Pettitt/sensitivity/climate/cross-sensor results, and `limitations_register`).
- **`outputs/reports/ML_AND_VALIDATION_AUDIT.json`**: Non-circular RF–AWEI discrepancy analysis, WorldCover/IO/S1 corroboration confusion matrices, and exploratory YOLOv8s-Seg audit.
- **`outputs/manifests/run_manifest.json`** & **`input_checksums.sha256`**: Run timestamp, git commit/dirty state, `config.yaml` SHA-256, library versions, timed stage exit codes, and SHA-256 checksums for all inputs and outputs.


# Scientific Methodology (`METHODOLOGY.md`)

**Study Area:** Moti Jheel Twin Reservoirs, Kanpur Nagar, Uttar Pradesh, India (`26.4761°N, 80.3141°E`; Projected CRS: **UTM Zone 44N / `EPSG:32644`**).

---

## 1. Study Area Boundary & Disjoint Spatial Mask Architecture (`jaldrishti/spatial.py`)

### 1.1 Vector Provenance and Projection
OpenStreetMap closed ways `33099232` (South compartment, 6 vertices) and `33099233` (North compartment, 13 vertices) are retrieved in `EPSG:4326` via Overpass API (`fetch_lake_boundary_osm.py`), saved with mandatory ODbL attribution (`© OpenStreetMap contributors (ODbL)`), and transformed to **metric UTM Zone 44N (`EPSG:32644`)** via `pyproj.Transformer(..., always_xy=True)`. All area, distance, and raster operations strictly enforce a metric projected CRS (`validate_crs_is_metric_utm()`).

### 1.2 Topological Integrity & Disjoint Domains
`load_validated_study_geometries()` verifies Shapely `is_valid` and `is_simple` status across all geometries and asserts zero geometric overlap between compartments (`compartment_overlap_m2 = 0.0`) and between the shoreline buffer and riparian ring (`buffer_riparian_overlap_m2 = 0.0`):
- **South Compartment (`way 33099232`)**: `26,527.62 m²` (`736.62 m` perimeter).
- **North Compartment (`way 33099233`)**: `27,893.33 m²` (`864.47 m` perimeter).
- **Combined Mapped Basin**: `54,420.95 m²` (`5.442 ha`, strictly basin footprint — *not* volumetric storage capacity).
- **10 m Shoreline Buffer (`shoreline_buffer_10m`)**: Dilates the union basin by `+10.0 m` (`70,635.47 m²`) to capture shoreline mixed pixels and minor vector georegistration offsets.
- **250 m Urban Riparian Ring (`riparian_ring_250m`)**: Annular difference `buffer(250 m) - buffer(10 m)` (`513,935.48 m²`), physically excluding water-basin pixels from urban vegetation (`NDVI`) and built-up (`NDBI`) statistics.

### 1.3 Canonical 10 m UTM Raster Grid & Pixel Inclusion Rule
`build_canonical_raster_masks()` constructs a North-up `10 m × 10 m` (`100 m²/px`) grid spanning `[431290..431950] E × [2928040..2929120] N` (`108 rows × 66 cols`). Every pixel is assigned using a strict **pixel-center-in-polygon (`shapely.contains_xy` / `covers`)** rule:
- `south_mask`: `266 px` (`26,600 m²` gridded)
- `north_mask`: `283 px` (`28,300 m²` gridded)
- `basin_mask`: `549 px` (`54,900 m²` gridded, disjoint union of south + north)
- `basin_buf_mask`: `710 px` (`71,000 m²`, containing `161 px` in the `10 m` transition edge zone)
- `riparian_ring_mask`: `5,133 px` (`513,300 m²`, zero overlap with `basin_buf_mask`)

---

## 2. Sentinel-2 Level-2A Acquisition & Preprocessing (`fetch_real_water_areas.py`)

### 2.1 Query Windows & Distinct-Date Deduplication
Microsoft Planetary Computer STAC (`sentinel-2-l2a`) is queried for **2016–2026** across two hydrologic seasons:
- **Pre-Monsoon (`MAM`)**: `March 1 – May 31` (annual low-stage / dry-season baseline).
- **Post-Monsoon (`OND`)**: `October 15 – December 25` (annual post-recession high-stage state).

STAC items are sorted by lowest scene-level `eo:cloud_cover` (pre-filter `<= 25%`) and grouped by **unique sensing date (`YYYY-MM-DD`)** so overlapping twin-tile products from the same satellite overpass cannot double-weight medians. Up to `418` candidate products (`~23–40/yr`) were logged in `data/interim/sentinel2_acquisition_inventory.json`. Across all `22` seasonal slots (`2016–2026 × 2 seasons`), **`44` distinct-date scenes** (`2` distinct dates per season, zero low-scene-count flags) achieved `100.0%` clear-sky AOI coverage (`aoi_clear_fraction = 1.0`, `710/710` valid `buf10` pixels per scene).

### 2.2 Processing Baseline `>= 04.00` Radiometric Harmonization
In January 2022, ESA introduced Processing Baseline `04.00`, shifting Sentinel-2 L2A `BOA` DN integers by `+1000` (`offset = -0.1000`). `harmonize_s2_l2a_reflectance()` inspects both item metadata (`s2:processing_baseline`) and band `raster:bands` offset fields:
$$\rho_{\text{BOA}} = \begin{cases} \text{clip}(\text{DN} \times 10^{-4} - 0.1,\; 0,\; 1), & \text{if PB} \ge 04.00 \\ \text{clip}(\text{DN} \times 10^{-4},\; 0,\; 1), & \text{if PB} < 04.00 \end{cases}$$
where `DN = 0` (`nodata`) is converted to `NaN` prior to compositing. Notice our 2016–2026 inventory captures `02.xx`, reprocessed `05.xx`, `S2A`, `S2B`, and `S2C` sensors cleanly under uniform scale.

### 2.3 Cloud Masking & Coregistered Resampling
Using dynamic GeoTIFF `ModelTiepoint`/`ModelPixelScale` transforms (nearest-neighbor spatial sampling directly onto canonical `EPSG:32644` 10 m pixel centers), `B02, B03, B04, B08` (native `10 m`) and `B11, B12, SCL` (native `20 m`) are co-registered without creating interpolation halo artifacts along edges. `mask_s2_clouds_scl()` excludes **SCL classes `[0, 1, 3, 8, 9, 10, 11]`** (nodata, defective/saturated pixels, cloud shadows, medium/high-probability clouds, cirrus, snow/ice). Seasonal per-pixel **nanmedian** composites eliminate residual haze or boat-wake transients.

---

## 3. Spectral Indices & Classification Uncertainty (`spectral_indices.py`)

Using harmonized BOA surface reflectance (`[0, 1]`):
- **AWEI_sh (Feyisa et al., 2014 — primary urban water index):**
  $$\text{AWEI}_{\text{sh}} = B_{02} + 2.5 B_{03} - 1.5(B_{08} + B_{11}) - 0.25 B_{12}$$
- **MNDWI (Xu, 2006):** $\text{MNDWI} = \frac{B_{03} - B_{11}}{B_{03} + B_{11}}$
- **NDWI (McFeeters, 1996):** $\text{NDWI} = \frac{B_{03} - B_{08}}{B_{03} + B_{08}}$
- **NDVI (Riparian Vegetation):** $\text{NDVI} = \frac{B_{08} - B_{04}}{B_{08} + B_{04}}$
- **NDBI (Riparian Built-Up):** $\text{NDBI} = \frac{B_{11} - B_{08}}{B_{11} + B_{08}}$

Water pixels are classified inside `basin_buf_mask` using the fixed physical threshold `AWEI_sh > 0.0` (`basin_mask` without buffer and `MNDWI > 0.0`, `NDWI > 0.0` retained for structural comparison).

### Shoreline Mixed-Pixel & Threshold Uncertainty (`compute_boundary_uncertainty`)
At `10 m` resolution along an `~105 m`-wide engineered channel, mixed boundary pixels ($N_{\text{edge}}$, water pixels adjacent in 4-connectivity to non-water pixels) each contribute up to $\pm 0.5$ pixel area error ($50\text{ m}^2$). Assuming independent edge errors yields the **RSS mixed-pixel uncertainty**:
$$\sigma_{\text{RSS}} = 0.5\, A_{\text{px}} \sqrt{N_{\text{edge}}}$$
while coherent bias (all shoreline pixels shifting inward or outward simultaneously) defines the **worst-case bound** $\Delta_{\text{bound}} = 0.5\, A_{\text{px}} N_{\text{edge}}$. Threshold stability is explicitly quantified across `AWEI_sh` thresholds `{-0.10, -0.05, 0.00, +0.05, +0.10}` plus mask/index alternatives.

---

## 4. Cross-Sensor Comparison & Machine Learning Design

### 4.1 Multi-Sensor Physical Corroboration
Because historical field GPS shoreline walks (`2016–2026`) cannot be reconstructed retroactively, the Sentinel-2 `AWEI_sh` trajectory is corroborated against four independent satellite/global datasets mapped onto the same canonical `EPSG:32644` grid:
1. **JRC Global Surface Water v1.3 (`jrc-gsw`, tile `80E_30Nv1_3_2020`)**: 1984–2020 Landsat aggregate occurrence and max water extent.
2. **ESA WorldCover 10 m (`2020 v100`, `2021 v200`)**: Global permanent water class `80`.
3. **Impact Observatory / Esri Annual LULC 10 m (`2017–2023`, zone `44R`)**: Water class `1` mapped consistently at 10 m UTM 44N.
4. **USGS Landsat 8 & 9 Collection 2 Level-2 (`2022–2026` OND)**: Explicitly filters `platform in ['landsat-8', 'landsat-9']` (eliminating SLC-off Landsat-7 `LE07` scan gaps), applies `QA_PIXEL` bits 1–4 masking and C2 L2 reflectance scaling (`DN * 0.0000275 - 0.2`), and compares `30 m` nearest-sampled `MNDWI > 0` with `S2 MNDWI`/`AWEI_sh`.
5. **Copernicus Sentinel-1 C-band SAR RTC (`2016–2026` OND)**: Dual-scene December `VV` and `VH` gamma-nought backscatter (`VV < -16 dB` specular open-water threshold), providing cloud- and illumination-independent radar evidence of smooth open water.

### 4.2 Non-Circular RF Audit & Exploratory YOLOv8s-Seg Demotion
- **RF–AWEI Discrepancy Resolution:** Prior RF accuracy metrics suffered circular training on `AWEI_sh`/`MNDWI` labels. Here, `MultiSpectralRandomForest` (`n_estimators=100`, `min_samples_split=5`, `seed=42`) is retrained strictly on 6 raw Sentinel-2 BOA bands (`B02, B03, B04, B08, B11, B12`) using **independent ESA WorldCover 2020 labels**, then tested out-of-sample on **ESA WorldCover 2021** and pooled **IO Annual LULC (2017–2023)**.
- **YOLOv8s-Seg Audit:** `models/jaldrishti_90plus_precision_model.pt` (`nc=1: water_body`, trained in Google Colab on an unavailable dataset) is evaluated directly across `2016–2026` OND `10 m` RGB crops (`640x640` bilinear upsampling, `conf=0.25, nms_iou=0.70`). Because `IoU = 0.275` (`Recall = 0.2837`, 0 detections in `8/11` years), it is formally demoted from primary analysis.


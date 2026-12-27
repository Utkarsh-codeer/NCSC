# Data Provenance, Licenses & Integrity Manifest (`DATA_PROVENANCE.md`)

---

## 1. Upstream Data Providers, Licenses & Attribution Matrix

| Dataset | Provider / Collection | Temporal Coverage | Resolution | License / Terms | Mandatory Attribution | Local Redistribution |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Sentinel-2 L2A MSI** | ESA Copernicus via Microsoft Planetary Computer (`sentinel-2-l2a`) | `2016–2026` (44 distinct dates composited) | `10 m` / `20 m` SWIR & SCL | Copernicus Sentinel Data Terms (Open, free & full access) | Contains modified Copernicus Sentinel data (`2016–2026`) | Aggregated CSVs & study crop `.npz` (`108x66`) shareable with attribution |
| **OSM Twin Reservoirs** | OpenStreetMap Overpass API (`ways 33099232, 33099233`) | Query snapshot `2026` | Vector vertices | **ODbL 1.0** (Share-Alike + Attribution required) | `© OpenStreetMap contributors (ODbL)` | Derived GeoJSON/GPX files must retain ODbL notice |
| **JRC Global Surface Water** | EC Joint Research Centre (`jrc-gsw`, tile `80E_30Nv1_3_2020`) | `1984–2020` (`v1.3`) | `0.00025°` (`~28 m`) | Copernicus / CC-BY 4.0 | EC JRC / Google (`Pekel et al., 2016`) | Cropped summary arrays & tabular statistics shareable with citation |
| **ESA WorldCover 10 m** | ESA WorldCover Consortium (`v100 2020`, `v200 2021`, `N24E078`) | `2020`, `2021` | `10 m` | **CC-BY 4.0** | `© ESA WorldCover project 2020/2021` | Cropped reference mask shareable with CC-BY 4.0 attribution |
| **IO / Esri Annual LULC** | Impact Observatory / Esri / Microsoft (`io-lulc-annual-v02`, `44R`) | `2017–2023` | `10 m` | **CC-BY 4.0** | Impact Observatory, Microsoft, and Esri | Cropped reference masks shareable with CC-BY 4.0 attribution |
| **USGS Landsat 8 & 9 C2 L2** | USGS/NASA (`landsat-c2-l2`, Path `144` Row `042`) | `2022–2026` OND | `30 m` | U.S. Public Domain (USGS/NASA) | Courtesy of U.S. Geological Survey | Public domain; crops & MNDWI metrics unrestricted |
| **Sentinel-1 C-Band SAR RTC** | ESA / Planetary Computer (`sentinel-1-rtc`) | `2016–2026` OND | `10 m` IW GRDH RTC | Copernicus Data Policy | Contains modified Copernicus Sentinel data (`2016–2026`) | Cropped `dB` arrays shareable with attribution |
| **NASA POWER MERRA-2** | NASA Langley Research Center POWER API | `2015-01-01` – `2026-12-31` | `0.5° × 0.625°` daily grid | U.S. Public Domain | Obtained from NASA POWER Project (GMAO MERRA-2) | Public domain; derived CSV/JSON unrestricted |
| **YOLOv8s-Seg Checkpoint** | Local weights `models/jaldrishti_90plus_precision_model.pt` | Pretrained `2026` (60 epochs) | Input `640×640` RGB | Repository MIT (`ultralytics` AGPL-3.0 runtime notice) | Internal Colab checkpoint (`/content/jaldrishti_high_precision_dataset`) | External Colab dataset **absent**; weights retained for exploratory benchmark only |

---

## 2. Cryptographic Input Checksums (Run `20261227T183321Z`)

Exact SHA-256 hashes recorded in `outputs/manifests/input_checksums.sha256` and verified against `outputs/manifests/run_manifest.json`:

```text
e884668ca2e5602a4a10598a7b65de50183dbf1f36f05bec6664c9466f893b8a  data/ground_truth/moti_jheel_osm_boundary.geojson
dab1f2ed7e9766e7b529b6a152e2cf8d75cc269cefc14b7130d023bc4036a334  data/ground_truth/moti_jheel_osm_data.json
800139718a3e07db10f1412d8b38968843460ad38aa415d5ff7bfffd7fc170e1  data/interim/sentinel2_acquisition_inventory.json
fe3e8a17e51825d5397bbefe7645689267a3f6ac728da36aafe65d10ab0ec681  data/processed/cross_sensor_validation.json
57fbe27096aa22d4b30ce15cec79a0e0f0c2da475ee97cca6f628ae754b758a1  data/processed/independent_reference_layers.npz
64a6b32dc0486edada3a4bffd7063fa451126f83bae86dbeb985bc12004daf6a  data/processed/moti_jheel_seasonal_composites.npz
f60f876e0b608e47063dba4bfd1c69d6f3b6be3c33597659d95ea63543d9135b  data/raw/kanpur_real_monsoon_rainfall.csv
60acbff0806a613c1f5e09548bac76c6bf46a04dd1a5fc77ed35fb9a98d3c46c  data/raw/moti_jheel_real_areas.csv
```

- **Configuration Digest (`config.yaml`):** `6407b30f6fa15bf9bcd22ada02922d130a82b570e7b474bf2bf0dbe93075d65c`

---

## 3. Data Immutability & Exclusion Governance

1. **Preservation of Raw Inputs:** Running `run_pipeline.py --clean --skip-fetch` cleans only derived `outputs/` artifacts (`figures/`, `tables/`, `reports/`, `manifests/`) and **never** deletes or overwrites `data/raw/`, `data/ground_truth/`, `data/interim/`, or `data/processed/`.
2. **Quarantined Legacy Artifacts:** All NCSC competition scripts, speculative forecasting utilities (`future_projections` calls / `3_future_extinction_forecast.png`), and fabricated/unverified survey engines have been moved to `archive/legacy_ncsc/`.
3. **Excluded Non-Verifiable Data:** `data/raw/community_interviews_template.csv` and `data/interviews/` lack primary transcripts or IRB consent records and are excluded from all statistical and manuscript claims.


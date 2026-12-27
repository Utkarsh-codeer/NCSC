# JalDrishti — Validation Status & Limitations (`VALIDATION_AND_LIMITATIONS.md`)

---

## 1. Module F & J Verification Matrix

| Requirement / Gap | Current Status | Details & Evidence |
| :--- | :--- | :--- |
| Authoritative `EPSG:32644` twin-compartment masks | `IMPLEMENTED AND VERIFIED` | `jaldrishti/spatial.py`; zero overlap between compartments or buffer vs riparian ring |
| S2 PB `>= 04.00` offset, `SCL` masking & 418-scene audit | `IMPLEMENTED AND VERIFIED` | `sentinel2_acquisition_inventory.json` (`44/44` clear distinct dates, `aoi_clear_fraction=1.0`) |
| Landsat 8/9 (`2022–2026`, no `LE07`) & JRC GSW | `IMPLEMENTED AND VERIFIED` | `cross_sensor_validation.json`; confirms pre-refill baseline & 2022–2026 high state |
| ESA WorldCover, IO LULC & Sentinel-1 SAR RTC | `IMPLEMENTED AND VERIFIED` | Independent EO corroboration (`AWEI_sh IoU=0.7591` vs IO LULC; S1 confirms 2022 South fill) |
| Non-circular RF retraining & RF–AWEI reconciliation | `IMPLEMENTED BUT UNVALIDATED` (EO proxy only) | Trained on WorldCover 2020, tested 2021 (`IoU=0.5620`, `Kappa=0.7067`) |
| Exploratory `YOLOv8s-Seg` audit | `IMPLEMENTED AND VERIFIED` (demoted) | `Recall=0.2837, IoU=0.2750` (0 detections in 8/11 years) |
| Stratified `n=300` reference sampling protocol | `PARTIALLY IMPLEMENTED` (awaiting labels) | `data/validation/stratified_reference_protocol.{csv,geojson}` exported (`75 × 4` strata) |
| Automated unit, integration & regression QA (`T1–T10`) | `IMPLEMENTED AND VERIFIED` | **32/32 `pytest` tests pass** (`test_research_qa.py` + core tests) |
| In-situ field DGPS perimeter, bathymetry & water quality | `NOT FOUND` | Retrospective `2016–2026` fieldwork impossible; current field survey needed |
| Blind manual VHR photo-interpretation labels | `NOT FOUND` | `LIM-02`: Protocol generated, awaiting independent human visual analyst |
| Verified stakeholder / IKS transcripts | `NOT FOUND` (Excluded) | `LIM-08`: Template interviews excluded; non-causal framing enforced |

---

## 2. Summary of Key Scientific Constraints (`LIM-01` – `LIM-08`)
1. **No Field Ground Truth (`LIM-01`, `LIM-02`):** Agreement statistics strictly reflect inter-sensor / EO-product consistency rather than in-situ field measurements.
2. **Mixed-Pixel Boundary Uncertainty (`LIM-03`):** Reported explicitly as `±320–572 m²` RSS (`±2,050–6,550 m²` coherent bound) per composite.
3. **No Volumetric Capacity (`LIM-04`):** OSM polygons (`54,420.95 m²`) represent surface footprint only, not bathymetric storage capacity.
4. **No Unverified Forecasts or Causal Overclaims (`LIM-05`, `LIM-06`, `Module K`):** `future_projections` (`2027–2035`), `annual_loss_pct`, and speculative human/water-quality claims were purged from primary deliverables.

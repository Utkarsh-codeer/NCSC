# JalDrishti — Validation Status, Remaining Gaps & Limitations (`VALIDATION_AND_LIMITATIONS.md`)

## 1. Post-Remediation Validation Status

| Criterion | Current Status | Notes |
| :--- | :--- | :--- |
| **Authoritative spatial clipping** | `IMPLEMENTED AND VERIFIED` | Clipped to OSM twin reservoirs (`ways 33099232, 33099233`, `54,420.95 m²`). |
| **Radiometric & cloud QA** | `IMPLEMENTED AND VERIFIED` | ESA PB $\ge 04.00$ `-0.1` offset applied; pixel-level `SCL` masking applied ($\ge 90\%$ clear AOI). |
| **Multi-index & cross-sensor checks** | `IMPLEMENTED AND VERIFIED` | `AWEI_sh`, `MNDWI`, `NDWI`, `NDVI`, `NDBI`, plus JRC GSW & Landsat C2 L2 cross-check. |
| **Non-circular ML & CV benchmarking** | `IMPLEMENTED AND VERIFIED` | Raw 6-band RF temporal holdout & real Moti Jheel RGB `YOLOv8s-Seg` eval completed. |
| **Automated test suite** | `IMPLEMENTED AND VERIFIED` | 24/24 `pytest` tests pass. |
| **Field DGPS perimeter & bathymetry** | `NOT FOUND` | Cannot be fabricated programmatically; physical site visit required. |
| **Manual high-res confusion matrix** | `NOT FOUND` | No sub-meter drone/aerial labels exist; benchmarks use `AWEI_sh` / JRC GSW proxies. |
| **Primary social / IKS survey data** | `NOT FOUND` | `iks_interviews.csv` is template data (`verified_field_data: false`) and excluded. |

---

## 2. Specific Technical & Scientific Nuances Observed
1. **Landsat 2023 Scene (`LE07`):** In `cross_sensor_validation.json`, the lowest-cloud Landsat C2 L2 scene selected in Oct–Dec 2023 was Landsat 7 (`LE07_L2SP_144042_20231212_02_T1`), which carries SLC-off scan-line gaps. Filtering strictly to `landsat-8`/`landsat-9` is recommended for future extensions.
2. **2022 Step-Change Interpretation:** Because Pettitt's test identifies an abrupt structural shift in 2022 (`23,567` $\to$ `45,200 m²`) driven by the South compartment refilling, simple linear projections (`future_projections.py`) exceed the `54,421 m²` basin ceiling by 2029 and are therefore explicitly clamped (`projections_basin_bounded_m2`).
3. **YOLOv8s-Seg Domain Mismatch:** Even with `numpy==1.26.4` enabling inference, the Colab-trained RGB model failed to detect Moti Jheel in 8 of 11 years (`Recall = 0.279`), confirming it should be reported strictly as a negative/baseline RGB comparison rather than an operational detector.

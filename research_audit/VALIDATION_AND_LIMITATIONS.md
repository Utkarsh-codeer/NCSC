# JalDrishti — Data Validation, Scientific Gaps & Limitations (`VALIDATION_AND_LIMITATIONS.md`)

## 1. Validation & Reproducibility Audit

| Criterion | Status | Evidence |
| :--- | :--- | :--- |
| **Ground-truth field observations** | `NOT FOUND` | `moti_jheel_perimeter.gpx` is a synthetic 60-point ellipse fallback (`osm_elements_found: 0`). No DGPS/Total Station survey exists. |
| **Independent validation data** | `NOT FOUND` | No high-resolution commercial imagery (e.g., Google Earth/Planet) or government bathymetry/gauge data used to validate NDWI masks. |
| **Pixel-level classification accuracy** | `NOT FOUND` | No confusion matrix, Kappa, or IoU computed for Moti Jheel NDWI masks. |
| **ML model evaluation on target site** | `NOT FOUND` | `MultiSpectralRandomForest` is untrained; `YOLOv8s-Seg` is unevaluated on Moti Jheel. |
| **Quality-control procedures** | `PARTIALLY IMPLEMENTED` | Scene-level `eo:cloud_cover < 25%` and manual `> 90,000 m²` anomaly exclusion for 2026; pixel-level `cloud_mask.py` is unused. |
| **Data provenance records** | `IMPLEMENTED BUT UNVALIDATED` | `moti_jheel_real_areas.json` and `kanpur_real_monsoon_rainfall.json` record scene IDs, dates, and API URLs, but `REAL_DATA_ANALYSIS.json` mislabels the synthetic GPX as an OSM 13-node polygon. |
| **Automated tests** | `IMPLEMENTED AND VERIFIED` | 11 `unittest` cases pass, covering only pure math helpers. |

---

## 2. Critical Methodological Errors & Scientific Weaknesses

1. **Unclipped Bounding-Box Area Aggregation (`fetch_real_water_areas.py:40-45, 146`):**
   NDWI water pixels (`NDWI > 0.0`) are summed over the entire `~3 km × 3 km` bounding box (`[80.2991, 26.4641, 80.3291, 26.4881]`) rather than clipped to Moti Jheel's basin boundary. Any urban waterlogging, fountain, swimming pool, or building shadow with `NDWI > 0.0` inside the 9 km² box is counted as "Moti Jheel water area."
2. **Hardcoded Tile Origin (`fetch_real_water_areas.py:61`):**
   `get_utm_pixel_bounds()` hardcodes `origin_x, origin_y = 399960.0, 3000000.0` (Sentinel-2 tile `T44RMQ`) instead of reading the GeoTIFF affine transform from the STAC item metadata. If a scene from an adjacent tile were selected, pixel slicing would fail or misalign.
3. **Unused Cloud/Shadow Masking (`cloud_mask.py` vs. `fetch_real_water_areas.py`):**
   `QA60` and `SCL` masking functions exist in `jaldrishti/preprocessing/cloud_mask.py` but are never applied.
4. **Absence of SWIR-Based Water Index (`MNDWI`) in Production:**
   McFeeters `NDWI` (`B03/B08`) is prone to false positives over built-up urban surfaces and dark shadows in dense cities like Kanpur. `MNDWI` (`B03/B11`) and `AWEI_sh` are coded in `spectral_indices.py` but never used.
5. **Contradictory Narratives & Hardcoded Chart Data:**
   - The real data shows a two-phase trajectory: decline from 2016 (`37,500 m²`) to 2019 (`27,400 m²`), followed by expansion to 2025 (`56,500 m²`), yielding a significant **positive** Mann-Kendall trend ($Z = +3.581$). Yet `prevention_and_precaution_engine.py` defaults to a shrinking-lake narrative.
   - `generate_scientific_charts.py:163` hardcodes IKS consensus percentages `[85, 78, 62, 54, 70]` rather than computing them from `data/interviews/iks_interviews.csv`, which itself is documented as template data.
6. **Bug in Decoupling Sign Check (`rainfall_correlation.py:66`):**
   `is_decoupled = bool(pearson_r < 0.35)` treats strong *negative* correlations (e.g., $r = -0.9$) as "decoupled" instead of checking `abs(pearson_r) < 0.35`.
7. **2026 Scene & Extrapolation:**
   `2026-06-24` is a monsoon-onset scene (`172,000 m²`, `14.37%` cloud); replacing it with a linear extrapolation (`58,100 m²`) and feeding that back into Mann-Kendall and OLS regression violates the requirement that trend tests use observed data only.

---

## 3. Recommended Improvements Before Journal Submission

1. **Clip to Verified Lake Polygon & Apply `SCL` Cloud Masking:** Acquire a verified Moti Jheel polygon (e.g., municipal cadastral/Khasra map or hand-digitized from high-res imagery), clip all raster operations to the basin + buffer, and apply `SCL` masking.
2. **Use `MNDWI` + `AWEI_sh` + Multi-Scene Seasonal Composites:** Replace single-date `NDWI` with seasonal median composites (pre-monsoon vs. post-monsoon) and compare `NDWI`, `MNDWI`, and `AWEI_sh` against high-resolution reference labels (Google Earth historical imagery) with full confusion matrices and Kappa/IoU.
3. **Remediate Statistical Pipeline:** Exclude extrapolated 2026 points from hypothesis tests; add lag-1 autocorrelation checks / Hamed-Rao modified Mann-Kendall; add Pettitt change-point detection to formally test the 2019–2020 regime shift.
4. **Replace Template Interviews or Remove IKS Claims:** Conduct IRB/ethics-compliant field surveys with verifiable consent and transcripts, or restrict the paper strictly to physical remote-sensing and hydrological analysis.
5. **Either Validate & Wire ML Models or Remove Them:** Train/evaluate `MultiSpectralRandomForest` and `YOLOv8s-Seg` on documented, open-access, target-site-validated splits—or omit them from the manuscript.


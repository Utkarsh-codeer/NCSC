# JalDrishti — Academic Research Readiness Assessment (`RESEARCH_READINESS.md`)

## Verdict: **NOT READY FOR PEER-REVIEWED JOURNAL SUBMISSION**

While JalDrishti is an impressive student-level science fair prototype (NCSC 2026–2027) that successfully retrieves real Sentinel-2 Level-2A scenes and NASA POWER precipitation data, **it does not currently meet the methodological, validation, or reproducibility standards of a peer-reviewed environmental science or remote-sensing journal**.

---

## 1. Strengths Suitable to Build Upon
1. **Authentic Primary Telemetry:** Real Sentinel-2 L2A `B03`/`B08` sub-windows (2016–2025, November scenes with $\le 0.46\%$ cloud cover) and NASA POWER MERRA-2 `PRECTOTCORR` data are genuinely fetched and archived with scene IDs.
2. **Transparent Anomaly Detection:** `run_real_data_analysis.py` explicitly identifies and documents the 2026-06-24 monsoon-flood scene (`172,000 m²`) rather than silently publishing it.
3. **Honest Trend Reversal Discovery:** `JALDRISHTI_AUDIT_AND_DOCUMENTATION.md` acknowledges that the real data exhibits a **non-monotonic two-phase trajectory** (2016–2019 decline followed by 2019–2025 expansion, overall $Z = +3.581$) rather than a simple monotonic shrinkage.

---

## 2. Blocking Gaps Preventing Publication

1. **Spatial Domain Error (Unclipped 3 km × 3 km Box):** Summing `NDWI > 0.0` across a `9 km²` urban bounding box in Kanpur without clipping to Moti Jheel's polygon conflates lake area with surrounding urban waterlogging, fountains, and shadows.
2. **Zero Ground-Truth & Accuracy Assessment:** No field survey, bathymetry, or high-resolution reference validation (confusion matrix, Kappa, IoU) exists for Moti Jheel. The GPX boundary is a synthetic 60-point ellipse (`osm_elements_found: 0`), yet reports falsely cite a 13-node OSM polygon.
3. **Sub-Optimal Index & Missing Cloud Mask:** Using single-date McFeeters `NDWI` without `MNDWI`/`AWEI_sh` or pixel-level `SCL` masking leaves results vulnerable to urban shadow and turbidity/algal bias.
4. **Statistical Rigor Gaps:** Inclusion of an extrapolated 2026 point in Mann-Kendall ($n=11$), absence of serial autocorrelation testing/pre-whitening, absence of change-point detection (e.g., Pettitt test) for the 2019 inflection, and a sign bug in `rainfall_correlation.py` (`pearson_r < 0.35`).
5. **ML & IKS Disconnect:** Random Forest is dead code; `YOLOv8s-Seg` (`jaldrishti_90plus_precision_model.pt`) has no training dataset in the repo, has lower checkpoint metrics (Mask mAP50 = `63.99%`) than claimed (`84.77%` / `90plus`), and is never applied to Moti Jheel. IKS interviews are template data, and Chart 4 hardcodes percentages.
6. **Reproducibility Failures:** Missing `config.yaml`, mismatched `requirements.txt` vs. `venv`, and documentation (`README.md`, `MODEL_CARD.md`) describing unimplemented GEE/Landsat pipelines.

---

## 3. Mandatory Pre-Submission Roadmap
1. **Digitize/Verify Basin Boundary:** Obtain an authoritative Moti Jheel boundary polygon and clip all raster indices to the basin + riparian buffer.
2. **Upgrade Remote Sensing:** Implement `SCL` pixel masking, compute multi-scene seasonal composites, compare `NDWI` vs. `MNDWI` vs. `AWEI_sh`, and perform stratified accuracy assessment against high-resolution imagery.
3. **Clean Statistical Pipeline:** Run Mann-Kendall (with Hamed-Rao autocorrelation check) and Pettitt change-point test strictly on observed 2016–2025 data.
4. **Remove or Substantiate ML & IKS:** Either train/validate ML models on Moti Jheel with full provenance or remove them from the paper; replace template interviews with IRB-approved field data or omit social survey claims.
5. **Align Code & Docs:** Fix `requirements.txt`, remove dead GEE references, and restore or deprecate `config.py`.


# JalDrishti — Academic Research Readiness Assessment (`RESEARCH_READINESS.md`)

## Verdict: **CODEBASE, DATA PIPELINE & EO CROSS-CORROBORATION PRODUCTION-GRADE; PHYSICAL FIELD VALIDATION & BLIND VHR LABELING STILL REQUIRED PRIOR TO JOURNAL SUBMISSION**

Every software engineering, geospatial boundary, radiometric harmonization, acquisition accounting, circular-ML, statistical multiplicity, meteorological alignment, claim-discipline, testing (`T1–T10`), and provenance requirement (**Modules A–M**) has been completed and verified cleanly.

---

## 1. Completed Modules A–M & T1–T10

1. **Repository & Provenance (`Module A`):** Legacy NCSC scripts & forecast plots quarantined to `archive/legacy_ncsc/`. `run_pipeline.py`, `jaldrishti/provenance.py`, and `requirements.lock.txt` generate verifiable SHA-256 manifests (`outputs/manifests/run_manifest.json`).
2. **Spatial Integrity (`Module B`):** Strict `EPSG:32644` validation, zero compartment overlap (`0.0 m²`), disjoint `shoreline_buffer_10m` (`710 px`) vs `riparian_ring_250m` (`5,133 px`), pixel-center inclusion rule, and dedicated cartographic maps (`fig01`).
3. **Sentinel-2 Preprocessing (`Modules C–D`):** Logged all `418` STAC candidates (`44` distinct-date scenes accepted, `aoi_clear_fraction = 1.0`), PB `>= 04.00` `-0.1` harmonization, `SCL` masking, shoreline mixed-pixel RSS/bound uncertainty, and `[-0.10, +0.10]` threshold stability.
4. **RF–AWEI Discrepancy & Independent EO Corroboration (`Modules E, F, I, J`):** Resolved circular RF leakage (`WorldCover 2020 -> 2021` retraining: `IoU = 0.5620, Kappa = 0.7067`), confirmed `AWEI_sh (buf10)` leads on pooled `IO LULC 2017–2023` (`IoU = 0.7591, Kappa = 0.8551`), excluded SLC-off Landsat-7 (`LE07`), incorporated 11-year Sentinel-1 C-band SAR RTC (independently confirming the `2022` South compartment refill), demoted `YOLOv8s-Seg` (`Recall = 0.2837`), and generated an `n = 300` stratified sampling protocol.
5. **Statistical & Climate Discipline (`Modules G, H, K, L, M, T1–T10`):** Added Hamed-Rao small-sample deflation safeguard, Sen 95% CIs, Holm-Bonferroni (`6` series), multi-window antecedent rainfall correlations, OLS collinearity/residual diagnostics, clean Module M docs (`docs/`), and **32/32 passing tests**.

---

## 2. Remaining Non-Software Prerequisites for Peer-Reviewed Publication
1. **Blind Human VHR Labeling (`LIM-02`):** Complete `human_reference_label` in `data/validation/stratified_reference_protocol.csv` (`n = 300`) using sub-meter (`<= 1 m`) commercial imagery independent of Sentinel-2 predictions.
2. **Present-Day Field Ground Truthing (`LIM-01`):** Execute DGPS waterline perimeter survey paired with concurrent Sentinel-2 overpasses and in-situ depth/water-quality checks (acknowledging historical `2016–2025` fieldwork cannot be collected retroactively).
3. **Operational Hydrological Records (`LIM-06`):** Obtain municipal intake, dredging, or valve logs from Kanpur Jal Sansthan / KMC if physical causality for the 2022 South basin refill is asserted in discussion.

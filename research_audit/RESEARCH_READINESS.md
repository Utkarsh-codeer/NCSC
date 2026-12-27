# JalDrishti — Academic Research Readiness Assessment (`RESEARCH_READINESS.md`)

## Verdict: **CODE & REMOTE-SENSING PIPELINE UPGRADED TO PRODUCTION QUALITY; PHYSICAL FIELD VALIDATION STILL REQUIRED BEFORE JOURNAL SUBMISSION**

All software-engineering, geospatial-clipping, radiometric-harmonization, cloud-masking, statistical-rigor, ML-evaluation, and reproducibility defects identified in the initial audit have been resolved on 100% real data.

---

## 1. Completed & Verified Technical Upgrades
1. **Spatial Clipping & Twin-Basin Discovery:** Replaced the unclipped `3×3 km` box with the authoritative OSM twin-reservoir polygons (`ways 33099232, 33099233`, `54,420.95 m²`), revealing that the South compartment dried during 2019–2021 (`0 m²`) and refilled in 2022 (`19,300 m²`).
2. **Radiometric & Cloud Hygiene:** Applied ESA Processing Baseline $\ge 04.00$ `-0.1` offset harmonization, pixel-level `SCL` masking, dynamic STAC `proj:transform` indexing, and 2-scene seasonal median compositing across both Pre-Monsoon (MAM) and Post-Monsoon (OND) for 2016–2026.
3. **Cross-Sensor & Multi-Variable Climate Checks:** Integrated **JRC GSW**, **Landsat C2 L2** (2022–2026), **NASA POWER** `PRECTOTCORR + T2M + RH2M` (all 11 years measured, no 2026 imputation), and **250 m riparian `NDVI`/`NDBI`**.
4. **Statistical & ML Rigor:** Implemented Hamed & Rao (1998) modified MK, Seasonal MK, Pettitt (1979) change-point detection (`2022, p = 0.0485`), non-circular 6-band RF holdout (`IoU = 0.7905, Kappa = 0.8740`), and honest `YOLOv8s-Seg` Moti Jheel evaluation (`IoU = 0.2686, Recall = 0.2790`).
5. **Automated Verification:** 24/24 `pytest` tests pass.

---

## 2. Remaining Non-Software Gaps Blocking Direct Journal Submission
1. **Empirical Field Ground Truth:** No physical DGPS shoreline walk, bathymetric depth sounding, or in-situ water-quality sampling (DO, pH, TDS, chlorophyll-a) has been performed on site.
2. **Independent Sub-Meter Reference Labels:** Pixel accuracy benchmarks compare against `AWEI_sh`/JRC proxies rather than manually photo-interpreted sub-meter commercial imagery (e.g., Google Earth/Planet).
3. **Primary Community Survey Data:** `data/interviews/iks_interviews.csv` remains unverified template data and is therefore excluded from all empirical results.
4. **Landsat 2023 `LE07` Filtering:** Future refinement should restrict `landsat-c2-l2` cross-validation strictly to `landsat-8`/`landsat-9` to avoid Landsat-7 SLC-off striping.

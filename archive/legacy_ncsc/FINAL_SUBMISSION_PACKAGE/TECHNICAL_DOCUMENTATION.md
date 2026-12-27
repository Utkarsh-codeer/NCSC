# JalDrishti (जलदृष्टि) — Technical & Scientific Reference

**Site:** Moti Jheel Twin Reservoirs, Kanpur Nagar, Uttar Pradesh, India ($26.4761^\circ\text{N}, 80.3141^\circ\text{E}$)  
**Data Sources:** ESA Copernicus Sentinel-2 L2A (Planetary Computer STAC), USGS Landsat C2 L2, JRC Global Surface Water, NASA POWER MERRA-2, OpenStreetMap Overpass API.

---

## 1. Remote Sensing Pipeline (`fetch_real_water_areas.py`)
- **Radiometric Harmonization (`harmonize_s2_l2a_reflectance`):** Aligns ESA Processing Baseline $\ge 04.00$ (`DN * 0.0001 - 0.1`) with pre-`04.00` scenes (`DN * 0.0001`).
- **Cloud Masking (`mask_s2_clouds_scl`):** Excludes SCL classes `[0, 1, 3, 8, 9, 10, 11]` and requires $\ge 90\%$ clear pixels over the AOI before 2-scene seasonal median compositing (Pre-Monsoon MAM and Post-Monsoon OND, 2016–2026).
- **Spatial Clipping:** Raster indices are clipped to the OSM twin-reservoir polygons (`way 33099232` South `26,527.6 m²`, `way 33099233` North `27,893.3 m²`, union `54,420.95 m²`) + `10 m` shoreline buffer, while `NDVI` and `NDBI` quantify the surrounding `250 m` riparian ring.
- **Water Indices:**
  - $\text{NDWI} = (B_{03} - B_{08}) / (B_{03} + B_{08})$
  - $\text{MNDWI} = (B_{03} - B_{11}) / (B_{03} + B_{11})$
  - $\text{AWEI}_{sh} = B_{02} + 2.5 B_{03} - 1.5 (B_{08} + B_{11}) - 0.25 B_{12}$

---

## 2. Statistical Suite (`jaldrishti/statistics/`)
- **Mann-Kendall & Hamed-Rao (1998):** Computes $S$, tie-corrected $\text{Var}(S)$, lag-1 rank autocorrelation, and variance-corrected $Z^*, p^*$.
- **Seasonal Mann-Kendall (Hirsch et al., 1982):** Aggregates within-season concordances across Pre-Monsoon and Post-Monsoon ($Z = +3.1976, p = 0.00139$).
- **Pettitt (1979) Change-Point Test:** Detects an abrupt step-change in **2022** ($K_T = 30.0, p = 0.0485$; mean `23,567` $\to$ `45,200 m²`).
- **Climate Attribution:** Correlates surface area with NASA POWER `PRECTOTCORR` ($r = -0.0600, p = 0.8610$), `T2M` ($r = +0.4270$), and `RH2M` ($r = +0.4224$) via pairwise and multiple OLS regression ($R^2 = 0.3603, F p = 0.3435$).

---

## 3. Machine Learning Evaluation (`evaluate_ml_models.py`)
- **Multi-Spectral Random Forest:** Trained on 2016–2021 raw 6 BOA bands (`B02, B03, B04, B08, B11, B12`) and evaluated on all `58,430` valid pixels of held-out 2022–2026 scenes (`IoU = 0.7905`, `F1 = 0.8830`, `Kappa = 0.8740`).
- **YOLOv8s-Seg:** Evaluated on real 2016–2026 Moti Jheel RGB crops (`Precision = 0.8783`, `Recall = 0.2790`, `IoU = 0.2686`, `Kappa = 0.4101`), documenting poor recall on 10 m RGB imagery relative to multi-spectral SWIR/NIR physics.

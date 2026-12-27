# JalDrishti — Complete Single-File Audit & Research Reference (`COMPLETE_RESEARCH_AUDIT.md`)

**Repository:** `/Users/anika/Downloads/Utkarsh/NCSC` (`JalDrishti v2.1.0`)  
**Study Site:** Moti Jheel Twin Reservoirs, Kanpur Nagar, Uttar Pradesh, India (`26.4761°N, 80.3141°E`; `EPSG:32644`)  
**OSM Mapped Basin Footprint (NOT Capacity):** `way 33099232` South (`26,527.62 m²`) + `way 33099233` North (`27,893.33 m²`) = `54,420.95 m²` (`5.442 ha`).

---

## 1. End-to-End Capabilities & Module A–M Status

| Component | Classification | Verified Evidence |
| :--- | :--- | :--- |
| Config, Locks & Provenance (`A`) | `IMPLEMENTED AND VERIFIED` | `config.yaml`, `requirements.lock.txt`, `run_pipeline.py`, `run_manifest.json` |
| Spatial Topology & Disjoint Masks (`B`) | `IMPLEMENTED AND VERIFIED` | `jaldrishti/spatial.py`; `0.0 m²` overlap; `buf10` (`710 px`) disjoint from `ring` (`5,133 px`) |
| Sentinel-2 Harmonization & `SCL` (`C–D`) | `IMPLEMENTED AND VERIFIED` | `418` STAC candidates audited; `44` distinct dates accepted; PB `>= 04.00` `-0.1` offset; RSS/bound edge unc. |
| Cross-Sensor Suite (`J`) | `IMPLEMENTED AND VERIFIED` | JRC GSW (`1984–2020`), WorldCover (`2020–2021`), IO LULC (`2017–2023`), Landsat 8/9 (`2022–2026`, no `LE07`), S1 SAR RTC (`2016–2026`) |
| Non-Circular RF & YOLO Audit (`E, I`) | `IMPLEMENTED BUT UNVALIDATED` (EO proxy) / `DEMOTED` | RF trained WorldCover 2020 -> 2021 (`IoU=0.5620, Kappa=0.7067`); YOLO demoted (`Recall=0.2837, IoU=0.2750`) |
| Independent Reference Protocol (`F`) | `PARTIALLY IMPLEMENTED` | `300`-pt stratified design (`stratified_reference_protocol.csv`) ready for blind analyst labeling |
| Non-Parametric Stats & Holm (`G`) | `IMPLEMENTED AND VERIFIED` | MK, Hamed-Rao (deflation safeguard), Seasonal MK, Sen + 95% CI, Pettitt, Holm-Bonferroni, 8-variant sensitivity |
| NASA POWER Climate OLS (`H`) | `IMPLEMENTED AND VERIFIED` | `PRECTOTCORR` (`JJAS`, `JAS`, `ON`, `HydroYr`), `T2M`, `RH2M`; VIF, Durbin-Watson, Shapiro-Wilk (`n=11`) |
| Clean Claims, Tables, Figs & Docs (`K–M`) | `IMPLEMENTED AND VERIFIED` | Forecasts & fake IKS removed; 8 PNG+PDF figures; Module M docs in `docs/` |
| Automated QA Suite (`T1–T10`) | `IMPLEMENTED AND VERIFIED` | **`pytest tests/ -v` $\to$ 32/32 passed** |
| Field DGPS, Bathymetry & VHR Labels | `NOT FOUND` | Disclosed in `outputs/reports/limitations_register.json` (`LIM-01`, `LIM-02`) |

---

## 2. Headline Verified Results (`outputs/reports/REAL_DATA_ANALYSIS.json`, `ML_AND_VALIDATION_AUDIT.json`)

- **Post-Monsoon `AWEI_sh` (`buf10`, `2016–2026`):** `21,300` (`2016`), `23,500` (`2017`), `24,900` (`2018`), `23,900` (`2019`), `23,400` (`2020`), `23,300` (`2021`), **`41,600`** (`2022`), `47,400` (`2023`), **`47,800`** (`2024`), `46,600` (`2025`), `44,000 m²` (`2026`) — all with RSS edge error `±403` to `±572 m²`.
- **South vs. North Asymmetry (`OND`):** South held `0 m²` open water in `2019–2021` (`0–2,200 m²` in S1 SAR `VV < -16 dB`), then refilled sharply to `18,100 m²` in `2022` and `19,600–23,300 m²` in `2023–2026` (`9,200–12,500 m²` S1 SAR), while North stayed persistent (`21,500–24,100 m²` from `2017–2026`, `Holm p = 0.01038`).
- **Trends & Regime Shift:**
  - **Seasonal MK (`n = 22`):** $Z = +3.358, p = 0.000785$, Seasonal Sen `= +2,841.3 m²/yr`.
  - **Post-Monsoon MK / Sen:** $Z = +2.180, p = 0.02927$, `Holm p = 0.11709`, Sen `= +2,871.4 m²/yr` [`95% CI: +400.0 to +4,175.0`]. Across all 8 sensitivity variants, Sen stays `+2,800` to `+3,175 m²/yr`.
  - **Pettitt Step-Change (`OND`):** **2022** ($K = 30.0, p = 0.0485$), pre-regime mean `23,383.3` $\to$ post-regime mean `45,480.0 m²` (`+94.5%`).
- **Meteorological Non-Association:** `JJAS` $r = -0.0743$ ($p = 0.828$), `ON` $r = +0.1888$ ($p = 0.578$), 4-predictor OLS `R² = 0.3895, Adj R² = -0.0174, F p = 0.4933`.
- **Cross-Product Corroboration (`IO Annual LULC 2017–2023`):** `AWEI_sh (buf10)` `Acc = 98.49%`, `F1 = 0.8630`, `IoU = 0.7591`, `Kappa = 0.8551` (outperforming WorldCover-trained RF `IoU = 0.7127` and exploratory YOLOv8s-Seg `IoU = 0.2750`).

---

## 3. Prerequisites Before Journal Submission
1. Blind human VHR labeling (`n = 300`) of `data/validation/stratified_reference_protocol.csv`.
2. Contemporary in-situ DGPS waterline survey & depth/water-quality checks.
3. Municipal hydrological logs if attributing operational causality to the 2022 refill.

# JalDrishti (जलदृष्टि) — Verified Technical & Audit Documentation

**Target Site:** Moti Jheel Twin Reservoirs, Kanpur Nagar, UP ($26.4761^\circ\text{N}, 80.3141^\circ\text{E}$)  
**Mapped OSM Basin Capacity:** `54,420.95 m²` (`5.442 ha`: South `way 33099232` = `26,527.6 m²`, North `way 33099233` = `27,893.3 m²`)

---

## 1. Verified Seasonal Sentinel-2 L2A & NASA POWER Dataset (2016–2026)

| Year | Pre-Monsoon `AWEI_sh` (m²) | Post-Monsoon `AWEI_sh` (m²) | South Post (m²) | North Post (m²) | JJAS Rain (mm) | JJAS Temp (°C) | Post RH (%) |
| :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2016 | 16,900 | 21,300 | 9,300 | 12,000 | 730.9 | 30.63 | 48.41 |
| 2017 | 9,500 | 23,500 | 500 | 21,500 | 806.5 | 30.77 | 49.08 |
| 2018 | 18,900 | 26,800 | 2,600 | 23,500 | 1,088.7 | 30.92 | 60.78 |
| 2019 | 21,100 | 25,000 | **0** | 24,400 | 967.6 | 31.18 | 77.26 |
| 2020 | 20,800 | 21,500 | **0** | 21,200 | 700.4 | 30.05 | 45.12 |
| 2021 | 18,700 | 23,300 | **0** | 23,200 | 854.1 | 30.05 | 70.88 |
| 2022 | 16,900 | 42,300 | 19,300 | 22,900 | 707.9 | 31.53 | 73.40 |
| 2023 | 38,100 | 47,400 | 22,900 | 24,100 | 711.5 | 30.64 | 55.15 |
| 2024 | 39,500 | 47,800 | 23,300 | 24,100 | 712.6 | 31.48 | 63.05 |
| 2025 | 42,500 | 46,300 | 22,500 | 23,600 | 907.7 | 30.30 | 73.92 |
| 2026 | 34,600 | 42,200 | 18,200 | 23,600 | 1,113.7 | 31.16 | 77.91 |

---

## 2. Verified Statistical & Model Outputs
- **Post-Monsoon Hamed-Rao Modified MK:** $Z^* = +2.1798, p^* = 0.02927, \tau = +0.5273$ (`lag1_acf = 0.379`).
- **Seasonal Mann-Kendall (Pre + Post):** $Z = +3.1976, p = 0.00139$, Seasonal Sen's Slope $= +2,781.7\text{ m}^2/\text{yr}$.
- **Pettitt Change-Point:** **2022** ($K_T = 30.0, p = 0.0485$; pre-shift mean `23,567 m²` $\to$ post-shift mean `45,200 m²`).
- **Climate Regression (`Rain + Temp + RH`):** JJAS rainfall $r = -0.0600$ ($p = 0.8610$); full model $R^2 = 0.3603, F p = 0.3435$ (decoupled).
- **Random Forest (6 raw bands, 2022–2026 holdout):** `IoU = 0.7905`, `F1 = 0.8830`, `Kappa = 0.8740`.
- **YOLOv8s-Seg (Moti Jheel RGB, `conf=0.25`):** `Precision = 0.8783`, `Recall = 0.2790`, `IoU = 0.2686`, `Kappa = 0.4101`.

---

## 3. Fieldwork & Validation Caveats
- All satellite measurements are clipped to OpenStreetMap vector boundaries (`ways 33099232, 33099233`) and cross-checked with JRC GSW (`23,200 m²` extent) and Landsat C2 L2 (2022–2026).
- Physical field DGPS perimeter walks, water depth/quality measurements, and verified primary community interviews (`data/interviews/iks_interviews.csv` is template data) remain uncollected and are required before academic journal submission.

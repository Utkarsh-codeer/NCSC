# JalDrishti — Statistical Analysis & Verification (`STATISTICAL_ANALYSIS.md`)

All statistical outputs are reproduced deterministically by `run_real_data_analysis.py` into `outputs/reports/REAL_DATA_ANALYSIS.json` and `outputs/tables/` strictly from observed `2016–2026` data (`n = 11`, zero forecasts in primary tables).

---

## 1. Non-Parametric Trend & Holm–Bonferroni Results (`n = 11`)

| Series | MK $S$ | $Z_{\text{orig}}$ | $p_{\text{orig}}$ | Lag-1 ACF | $Z^*_{\text{HR}}$ | $p^*_{\text{HR}}$ | Holm Adj $p$ | Sig ($\alpha=0.05$) | Sen's Slope [95% CI] |
| :--- | ---: | ---: | :---: | ---: | ---: | :---: | :---: | :---: | :--- |
| **North Compartment OND** | `+41` | `+3.1330` | `0.00173` | `+0.3028` | `+3.1330` | `0.00173` | **`0.01038`** | **True** | Stable monotone expansion |
| **Pre-Monsoon AWEI_sh (`buf10`)** | `+33` | `+2.4912` | `0.01273` | `+0.1164` | `+2.4912` | `0.01273` | `0.06366` | False | `+2,700.0` [`+300.0`, `+4,600.0`] |
| **Post-Monsoon AWEI_sh (`buf10`)** | `+29` | `+2.1798` | `0.02927` | `+0.4636` | `+2.1798` | `0.02927` | `0.11709` | False | **`+2,871.4`** [`+400.0`, `+4,175.0`] |
| **Riparian 250 m Mean NDVI** | `+27` | `+2.0241` | `0.04296` | `-0.1416` | `+2.0241` | `0.04296` | `0.12888` | False | — |
| **Riparian 250 m Mean NDBI** | `-25` | `-1.8684` | `0.06171` | `-0.4566` | `-1.8684` | `0.06171` | `0.12888` | False | — |
| **South Compartment OND** | `+20` | `+1.4959` | `0.13469` | `+0.4658` | `+1.4959` | `0.13469` | `0.13469` | False | Discrete step fill in 2022 |
| **Seasonal MK (Pre + Post, `n=22`)** | **`+62`** | **`+3.3579`** | **`0.000785`** | — | — | — | — | Pooled test | **`+2,841.3 m²/yr`** |

---

## 2. Pettitt Change-Point & Sensitivity Invariance
- **Post-Monsoon Pettitt Shift:** **Year `2022`** ($K_T = 30.0, p = 0.04852$), raising mean water extent from `23,383.33 m²` (`2016–2021`) to `45,480.0 m²` (`2022–2026`; `+22,096.67 m²` or **`+94.5%`**).
- **Pre-Monsoon Pettitt Shift:** `2023` ($K_T = 28.0, p = 0.07835$; `17,928.57` $\to$ `41,150.0 m²`).
- **8-Variant Threshold/Mask Sensitivity (`buf10 AWEI_sh` `-0.10..+0.10`, strict `basin`, `MNDWI`, `NDWI`):** Sen's slope spans `+2,800.0` to `+3,175.0 m²/yr`, and Pettitt change-point locks at **`2021–2022` (`p = 0.0485`)** across all eight configurations.

---

## 3. Antecedent Rainfall & Multivariate Climate OLS
- **Antecedent Windows vs. Post-Monsoon Area:**
  - `JJAS (Jun–Sep)`: $r = -0.0743$ ($p = 0.8281$), $\rho = +0.0273$ ($p = 0.9366$)
  - `JAS (Jul–Sep)`: $r = -0.0252$ ($p = 0.9413$), $\rho = +0.1273$ ($p = 0.7092$)
  - `ON (Oct–Nov)`: $r = +0.1888$ ($p = 0.5783$), $\rho = -0.0727$ ($p = 0.8317$)
  - `HydroYear (Dec–Nov)`: $r = -0.0060$ ($p = 0.9860$), $\rho = -0.0909$ ($p = 0.7904$)
- **4-Predictor OLS (`JJAS + ON + T2M_JJAS + RH2M_OND`, `df_model=4, df_resid=6`):**
  - $R^2 = 0.3895$, **Adjusted $R^2 = -0.0174$**, $F = 0.9572, p = 0.4933$ (non-significant).
  - VIFs: `[1.251 – 3.561]`; Durbin-Watson `= 1.4105`; Shapiro-Wilk `W = 0.9653, p = 0.8356`.
  - Statistical association tests cannot isolate hydraulic pumping/desilting causality without engineering logs.

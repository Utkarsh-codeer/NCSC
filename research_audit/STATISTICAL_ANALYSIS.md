# JalDrishti — Statistical Analysis Audit (`STATISTICAL_ANALYSIS.md`)

All statistical tests were executed strictly on **observed** 2016–2026 seasonal Sentinel-2 `AWEI_sh` composites (`n = 11`, zero extrapolated points) and measured NASA POWER meteorology (`outputs/reports/REAL_DATA_ANALYSIS.json`).

---

## 1. Statistical Methods Implemented

| Method | Code Reference | Status |
| :--- | :--- | :--- |
| Original & Hamed-Rao (1998) Modified Mann-Kendall | `jaldrishti/statistics/mann_kendall.py` | `IMPLEMENTED AND VERIFIED` |
| Seasonal Mann-Kendall & Seasonal Sen's Slope (Hirsch et al., 1982) | `jaldrishti/statistics/mann_kendall.py` | `IMPLEMENTED AND VERIFIED` |
| Sen's Slope Estimator | `jaldrishti/statistics/sens_slope.py` | `IMPLEMENTED AND VERIFIED` |
| Pettitt (1979) Non-Parametric Change-Point Test | `jaldrishti/statistics/change_point.py` | `IMPLEMENTED AND VERIFIED` |
| Pearson / Spearman Correlation (fixed `abs(r)`) & Multivariate OLS | `jaldrishti/statistics/rainfall_correlation.py` | `IMPLEMENTED AND VERIFIED` |
| Basin-Bounded OLS Projections with 95% Prediction Intervals | `jaldrishti/statistics/future_projections.py` | `IMPLEMENTED BUT UNVALIDATED` |

---

## 2. Verified Outputs (`outputs/reports/REAL_DATA_ANALYSIS.json`)

### 2.1 Trend & Autocorrelation Tests (2016–2026, $n=11$)
- **Post-Monsoon `AWEI_sh` (`buf10`):**
  - Original MK: $S = 29, \text{Var}(S) = 165.0, Z = +2.1798, p = 0.02927, \tau = +0.5273$ (`increasing`).
  - Hamed-Rao Modified MK: `lag1_rank_autocorr = 0.379` (no significant lags at 95% threshold; correction factor `1.0`), $Z^* = +2.1798, p^* = 0.02927$.
  - Sen's Slope: $+2,777.8\text{ m}^2/\text{yr}$ ($+13.04\%/\text{yr}$ relative to 2016 `21,300 m²`).
- **Pre-Monsoon `AWEI_sh` (`buf10`):**
  - Hamed-Rao Modified MK: $S = 30, Z^* = +2.2645, p^* = 0.02354, \tau = +0.5455$, Sen's Slope $= +2,788.9\text{ m}^2/\text{yr}$.
- **Seasonal Mann-Kendall (Pre-Monsoon + Post-Monsoon):**
  - $S = 59, \text{Var}(S) = 329.0, Z = +3.1976, p = 0.001386, \tau = +0.5364$, Seasonal Sen's Slope $= +2,781.7\text{ m}^2/\text{yr}$.
- **Compartment Breakdown (Post-Monsoon):**
  - South (`way 33099232`): $Z^* = +1.3384, p^* = 0.1808$ (`no_trend` monotonically because it stayed `0 m²` from 2019–2021 then stepped up in 2022).
  - North (`way 33099233`): $Z^* = +1.5665, p^* = 0.1172$ (historically stable around `21.2k–24.4k m²` after 2017).
- **250 m Riparian Ring:**
  - `NDVI`: Significant increase ($Z = +2.024, p = 0.0430$; Hamed-Rao $Z^* = +3.737, p^* = 0.00019$).
  - `NDBI`: No significant trend ($Z^* = -0.934, p^* = 0.3502$).

### 2.2 Pettitt Change-Point Detection
- **Post-Monsoon:** Significant step change at **2022** ($K_T = 30.0, p = 0.0485$), with pre-2022 mean $= 23,566.7\text{ m}^2$ shifting to post-2022 mean $= 45,200.0\text{ m}^2$ ($+21,633.3\text{ m}^2$ or $+91.8\%$).
- **Pre-Monsoon:** Inflection at **2023** ($K_T = 28.0, p = 0.0784$; `17,542.9` $\to$ `38,675.0 m²`), lagging post-monsoon by one dry season following the 2022 South basin refill.

### 2.3 Meteorological Coupling & Multivariate OLS Regression
- **Same-Year JJAS Rainfall vs. Post-Monsoon Area:** Pearson $r = -0.0600$ ($p = 0.8610$, $R^2 = 0.0036$), Spearman $\rho = 0.0000$ ($p = 1.000$).
- **JJAS Mean Temperature (`T2M`):** $r = +0.4270$ ($p = 0.1903$), $\rho = +0.5239$ ($p = 0.0981$).
- **Post-Monsoon RH (`RH2M`):** $r = +0.4224$ ($p = 0.1956$), $\rho = +0.4455$ ($p = 0.1697$).
- **Multiple OLS (`Rain + Temp + RH`):** $R^2 = 0.3603$, Adjusted $R^2 = 0.0861$, $F = 1.314$, $p = 0.3435$ (`climate_model_significant = false`).

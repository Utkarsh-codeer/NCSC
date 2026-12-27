# Statistical Methods & Verified Outputs (`STATISTICAL_METHODS.md`)

All statistical computations are performed strictly on **observed** `2016–2026` seasonal composites (`n = 11` years; zero extrapolated data points) and measured **NASA POWER MERRA-2** records. Missing/`NaN` entries are excluded symmetrically across values, timestamps, and regression rows.

---

## 1. Non-Parametric Trend Tests (`jaldrishti/statistics/mann_kendall.py`)

### 1.1 Original Mann-Kendall Test
For time series $x_1, \dots, x_n$:
$$S = \sum_{i=1}^{n-1} \sum_{j=i+1}^{n} \operatorname{sgn}(x_j - x_i), \qquad \operatorname{Var}(S) = \frac{n(n-1)(2n+5) - \sum_{k=1}^{g} t_k(t_k-1)(2t_k+5)}{18}$$
$$Z = \begin{cases} (S-1)/\sqrt{\operatorname{Var}(S)}, & S>0 \\ 0, & S=0 \\ (S+1)/\sqrt{\operatorname{Var}(S)}, & S<0 \end{cases}, \qquad \tau = \frac{S}{\frac{1}{2}n(n-1)}$$

### 1.2 Hamed & Rao (1998) Modified Mann-Kendall + Deflation Safeguard
To account for serial correlation in detrended rank residuals $R_i$, lag-k autocorrelations $r_k$ exceeding the 95% normal significance bound adjust variance by factor $n/n_s^*$. Because empirical autocorrelation estimates at $n \le 15$ can artificially *deflate* $n/n_s^* < 1.0$, `compute_modified_mann_kendall_hamed_rao()` flags `small_sample_variance_deflation_warning = True` whenever $n/n_s^* < 1.0$ and reports `p_value_conservative = max(p_original, p_modified)` alongside raw and modified estimates.

### 1.3 Hirsch–Slack–Smith (1982) Seasonal Mann-Kendall
Sums within-season statistics across $M = 2$ hydrologic seasons (`pre_monsoon`, `post_monsoon`):
$$S_{\text{seas}} = \sum_{m=1}^{M} S_m, \qquad \operatorname{Var}(S_{\text{seas}}) = \sum_{m=1}^{M} \operatorname{Var}(S_m)$$
yielding a continuum-corrected standardized $Z_{\text{seas}}$ and the **Seasonal Sen's slope** across all within-season pairwise differences.

### 1.4 Holm–Bonferroni Family-Wise Error Control (`apply_holm_bonferroni`)
Across $k = 6$ primary annual series tested simultaneously (Post-Monsoon total, Pre-Monsoon total, South compartment, North compartment, Riparian `NDVI`, Riparian `NDBI`), raw two-sided p-values $p_{(1)} \le \dots \le p_{(k)}$ are step-down adjusted as:
$$p^{\text{Holm}}_{(i)} = \max_{j \le i} \min\!\left(1,\; (k - j + 1) p_{(j)}\right)$$

---

## 2. Sen's Slope & Gilbert (1987) 95% Confidence Interval (`sens_slope.py`)

For all $N = \binom{n}{2} = 55$ pairwise slopes $Q_{ij} = (x_j - x_i) / (t_j - t_i)$ ($i < j$):
$$\hat{\beta}_{\text{Sen}} = \operatorname{median}(Q_{ij})$$
Using $C_{\alpha} = z_{0.975} \sqrt{\operatorname{Var}(S)}$ (`1.95996 * sqrt(Var(S))`), lower and upper order-statistic ranks $M_1 = (N - C_{\alpha})/2$ and $M_2 = (N + C_{\alpha})/2$ are linearly interpolated across sorted $Q_{(1)} \le \dots \le Q_{(N)}$ to obtain `[ci_95_lower, ci_95_upper]`. Percentage change is computed relative to the initial observed baseline year (`2016`) and explicitly named **`annual_change_pct`** (positive = expansion).

---

## 3. Pettitt (1979) Non-Parametric Change-Point Test (`change_point.py`)

Identifies a single distributional shift without normality assumptions:
$$U_{t,T} = \sum_{i=1}^{t} \sum_{j=t+1}^{T} \operatorname{sgn}(x_i - x_j), \qquad K_T = \max_{1 \le t < T} |U_{t,T}|, \qquad p \approx 2 \exp\!\left(\frac{-6 K_T^2}{T^3 + T^2}\right)$$

---

## 4. Verified Results (`2016–2026`, `outputs/reports/REAL_DATA_ANALYSIS.json`)

### 4.1 Trend & Holm-Bonferroni Summary (`n = 11` per annual series)
| Series | $S$ | $\tau$ | $Z_{\text{orig}}$ | $p_{\text{orig}}$ | Lag-1 ACF | $p_{\text{HR}}$ | $p_{\text{Holm}}$ | Holm Sig ($\alpha=0.05$) | Sen's Slope [95% CI] |
| :--- | ---: | ---: | ---: | :---: | ---: | :---: | :---: | :---: | :--- |
| **North Compartment OND** | `+41` | `+0.745` | `+3.133` | `0.00173` | `+0.303` | `0.00173` | **`0.01038`** | **True** | `+220 m²/yr` (monotone steady rise) |
| **Pre-Monsoon AWEI_sh (`buf10`)** | `+33` | `+0.600` | `+2.491` | `0.01273` | `+0.116` | `0.01273` | `0.06366` | False | `+2,700.0` [`+300.0`, `+4,600.0`] |
| **Post-Monsoon AWEI_sh (`buf10`)** | `+29` | `+0.527` | `+2.180` | `0.02927` | `+0.464` | `0.02927` | `0.11709` | False | **`+2,871.4`** [`+400.0`, `+4,175.0`] |
| **Riparian 250 m Mean NDVI** | `+27` | `+0.491` | `+2.024` | `0.04296` | `-0.142` | `0.04296` | `0.12888` | False | — |
| **Riparian 250 m Mean NDBI** | `-25` | `-0.455` | `-1.868` | `0.06171` | `-0.457` | `0.06171` | `0.12888` | False | — |
| **South Compartment OND** | `+20` | `+0.364` | `+1.496` | `0.13469` | `+0.466` | `0.13469` | `0.13469` | False | Discrete 2022 step-fill, non-monotone |
| **Seasonal MK (Pre + Post, $n=22$)** | **`+62`** | `+0.564` | **`+3.358`** | **`0.000785`** | — | — | — | Pooled test | **`+2,841.3 m²/yr`** |

> **Statistical Interpretation Note:** Individually, Post-Monsoon (`p = 0.0293`) and Pre-Monsoon (`p = 0.0127`) `AWEI_sh` series show statistically significant positive slopes (`+13.48%/yr` and `+15.98%/yr` vs 2016), and pooling seasons strengthens evidence (`Seasonal MK p = 0.000785`). However, under conservative family-wise Holm-Bonferroni correction across all 6 concurrent series, only the North compartment survives (`Holm p = 0.0104`), whereas the South compartment behaves physically as an abrupt **discrete 2022 step shift** rather than a gradual monotone drift (`Pettitt K = 30.0, p = 0.0485`, jumping mean basin water from `23,383.3 m²` in `2016–2021` to `45,480.0 m²` in `2022–2026`, `+94.5%`). Pre-monsoon shifts one dry season later at `2023` (`K = 28.0, p = 0.0784`, `17,928.6 -> 41,150.0 m²`).

### 4.2 Threshold & Spatial-Mask Sensitivity Matrix (Post-Monsoon `2016–2026`)
| Variant | Mean Area (`m²`) | MK $Z$ | MK $p$ | Sen's Slope (`m²/yr`) | Pettitt Year ($p$) |
| :--- | ---: | ---: | :---: | ---: | :---: |
| `AWEI_sh > -0.10 (buf10)` | `41,481.8` | `+1.868` | `0.06171` | `+2,800.0` | `2021 (0.0485)` |
| `AWEI_sh > -0.05 (buf10)` | `37,354.5` | `+2.024` | `0.04296` | `+2,940.0` | `2021 (0.0485)` |
| **`AWEI_sh > 0.00 (buf10, primary)`** | `33,427.3` | `+2.180` | `0.02927` | **`+2,871.4`** | **`2022 (0.0485)`** |
| `AWEI_sh > +0.05 (buf10)` | `30,518.2` | `+2.577` | `0.00997` | `+3,012.5` | `2022 (0.0485)` |
| `AWEI_sh > +0.10 (buf10)` | `27,472.7` | `+2.733` | `0.00628` | `+2,980.0` | `2022 (0.0485)` |
| `AWEI_sh > 0.00 (basin only)` | `32,972.7` | `+2.647` | `0.00812` | `+2,885.7` | `2022 (0.0485)` |
| `MNDWI > 0.00 (buf10)` | `37,618.2` | `+2.803` | `0.00507` | `+3,175.0` | `2021 (0.0485)` |
| `NDWI > 0.00 (buf10)` | `31,009.1` | `+3.045` | `0.00232` | `+2,900.0` | `2022 (0.0485)` |

### 4.3 Antecedent Precipitation & Multivariate OLS Diagnostics (`rainfall_correlation.py`)
- **Antecedent Precipitation Windows vs. Post-Monsoon `AWEI_sh` (`n = 11`):**
  - `JJAS (Jun–Sep)`: Pearson $r = -0.0743$ ($p = 0.8281$), Spearman $\rho = +0.0273$ ($p = 0.9366$)
  - `JAS (Jul–Sep)`: Pearson $r = -0.0252$ ($p = 0.9413$), Spearman $\rho = +0.1273$ ($p = 0.7092$)
  - `ON (Oct–Nov)`: Pearson $r = +0.1888$ ($p = 0.5783$), Spearman $\rho = -0.0727$ ($p = 0.8317$)
  - `HydroYear (Dec–Nov)`: Pearson $r = -0.0060$ ($p = 0.9860$), Spearman $\rho = -0.0909$ ($p = 0.7904$)
- **Multiple OLS (`jjas_rainfall + on_post_trans + jjas_temp + post_rh`, `n=11, df_model=4, df_resid=6`):**
  - $R^2 = 0.3895$, **Adjusted $R^2 = -0.0174$**, $F = 0.9572$, **$p = 0.4933$ (`climate_model_significant = False`)**.
  - Individual coefficient $p$-values all $\ge 0.2015$; VIFs acceptable (`1.25 – 3.56`); Durbin-Watson $= 1.4105$; Shapiro-Wilk residual normality $W = 0.9653, p = 0.8356$. Statistical decoupling does **not** prove physical causation without engineering intake/discharge records.


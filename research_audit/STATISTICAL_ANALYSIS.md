# JalDrishti — Statistical Analysis Audit (`STATISTICAL_ANALYSIS.md`)

All statistical modules in `jaldrishti/statistics/` were audited for mathematical correctness, assumptions, missing-data treatment, and verified outputs in `outputs/reports/REAL_DATA_ANALYSIS.json`.

---

## 1. Implemented Statistical Methods

| Method | File & Function | Status | Implemented? |
| :--- | :--- | :--- | :--- |
| **Mann-Kendall Trend Test** | `jaldrishti/statistics/mann_kendall.py:12` (`compute_mann_kendall_test`) | `IMPLEMENTED AND VERIFIED` | Yes (original non-seasonal) |
| **Sen's Slope Estimator** | `jaldrishti/statistics/sens_slope.py:11` (`compute_sens_slope`) | `IMPLEMENTED AND VERIFIED` | Yes |
| **Pearson & Spearman Correlation** | `jaldrishti/statistics/rainfall_correlation.py:13` (`correlate_water_with_rainfall`) | `IMPLEMENTED AND VERIFIED` | Yes |
| **OLS Linear Projections** | `jaldrishti/statistics/future_projections.py:13` (`compute_future_projections`) | `IMPLEMENTED BUT UNVALIDATED` | Yes |
| **Seasonal Mann-Kendall** | — | `NOT FOUND` | No |
| **Autocorrelation / Pre-Whitening** | — | `NOT FOUND` | No |
| **Change-Point Detection (e.g. Pettitt)** | — | `NOT FOUND` | No |

---

## 2. Method-by-Method Technical Audit

### 2.1 Mann-Kendall Trend Test (`compute_mann_kendall_test`)
- **Mathematical Basis:** Computes $S = \sum_{k=1}^{n-1}\sum_{j=k+1}^{n} \text{sgn}(x_j - x_k)$, tie-corrected variance $\text{Var}(S) = \frac{1}{18}[n(n-1)(2n+5) - \sum t(t-1)(2t+5)]$, continuity-corrected $Z = (S \mp 1)/\sqrt{\text{Var}(S)}$, two-tailed $p = 2(1 - \Phi(|Z|))$, and Kendall's $\tau = 2S / [n(n-1)]$.
- **Input & Sampling:** Annual post-monsoon water area ($n = 11$, 2016–2026, where 2026 is linearly extrapolated to `58,100 m²`). Significance threshold $\alpha = 0.05$.
- **Verified Output (`REAL_DATA_ANALYSIS.json`):**
  - $S = 47$, $\text{Var}(S) = 165.0$, $Z = +3.5811$, $p = 0.000342$, $\tau = +0.8545$, `trend = "increasing"`, `is_significant = true`.
- **Assumptions & Gaps:**
  - **Serial Correlation:** Not tested or corrected (no Durbin-Watson, lag-1 ACF check, or Hamed-Rao / Yue-Wang variance correction). Positive autocorrelation in multi-year water storage can inflate $|Z|$ and understate $p$.
  - **Sample Size & Extrapolation:** Including an extrapolated 2026 point artificially adds $+10$ positive pairs to $S$. Excluding 2026 ($n=10$, 2016–2025) would still show an increasing trend, but any trend test should operate strictly on observed data.
  - **Seasonality:** Annual sampling (1 November scene/year) avoids intra-annual seasonality, assuming consistent post-monsoon hydro-period timing.

### 2.2 Sen's Slope Estimator (`compute_sens_slope`)
- **Mathematical Basis:** $\hat{\beta} = \text{median}_{k < j} \left(\frac{y_j - y_k}{t_j - t_k}\right)$; percentage rate $= (\hat{\beta} / y_{\text{base}}) \times 100$.
- **Verified Output:** $\hat{\beta} = +2,700.0\text{ m}^2/\text{year}$ ($+7.20\%/\text{year}$ relative to 2016 baseline `37,500 m²`).
- **Note:** `run_real_data_analysis.py:139` has a comment `# Normalise key names (function returns 'slope' not 'sens_slope')`, whereas `compute_sens_slope` actually returns `'sens_slope'`. It works only because of the `.get('slope', ss.get('sens_slope', 0))` fallback.

### 2.3 Rainfall Decoupling Correlation (`correlate_water_with_rainfall`)
- **Mathematical Basis:** `scipy.stats.pearsonr` ($r$, $p$, $R^2$) and `scipy.stats.spearmanr` ($\rho$, $p$) after pairwise `NaN` removal.
- **Hardcoded Threshold:** `decoupling_detected = (pearson_r < 0.35)`. Note that this flags *any* negative correlation (even $r = -0.90$) as "decoupled" because it checks `pearson_r < 0.35` rather than `abs(pearson_r) < 0.35`!
- **Verified Output:** $r = -0.3267$ ($p = 0.3268$, $R^2 = 0.1067$), $\rho = -0.1909$ ($p = 0.5739$), `decoupling_detected = true`.
- **Methodological Limitation:** Correlating raw annual water area against same-year JJAS rainfall ignores multi-year groundwater/storage lag and the non-stationarity of the 2016–2019 decline followed by 2019–2025 expansion.

### 2.4 Future Projections (`compute_future_projections`)
- **Mathematical Basis:** Simple OLS regression (`scipy.stats.linregress`) on 2016–2026 (`slope = +2,743.64 m²/yr`, `R² = 0.7975`, `p = 0.00021`), projecting `60,843.6 m²` (2027) to `82,792.7 m²` (2035), with `collapse_year = null` and `extinction_year = null`.
- **Contradiction in Codebase:** `jaldrishti/reporting/prevention_and_precaution_engine.py` uses hardcoded negative defaults (`slope = -3850.0`, `collapse_year = 2031`, `extinction_year = 2036`) when generating restoration guides, directly contradicting the positive trend in `REAL_DATA_ANALYSIS.json`. Moreover, linear extrapolation to `82,792.7 m²` exceeds Moti Jheel's physical basin capacity (~`63,000 m²`) without bounding.


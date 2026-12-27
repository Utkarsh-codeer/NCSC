"""
Meteorological Correlation, Antecedent Window Evaluation, and Multivariate OLS
with Full Assumption Diagnostics (Module H1-H12).
"""

from typing import Any, Dict, List, Optional, Union
import numpy as np
import pandas as pd
from scipy import stats


def correlate_water_with_rainfall(
    water_series: Union[List[float], np.ndarray, pd.Series],
    rainfall_series: Union[List[float], np.ndarray, pd.Series],
    years: Optional[List[int]] = None,
    decoupling_r_threshold: float = 0.35,
    alpha: float = 0.05,
) -> Dict[str, Union[float, str, bool, int]]:
    """Compute Pearson and Spearman correlation between water extent and precipitation."""
    w = np.asarray(water_series, dtype=np.float64)
    r = np.asarray(rainfall_series, dtype=np.float64)

    if len(w) != len(r):
        raise ValueError(f"Length mismatch: water_series ({len(w)}) vs rainfall_series ({len(r)}).")
    if len(w) < 3:
        raise ValueError("At least 3 points required for correlation analysis.")

    valid = ~(np.isnan(w) | np.isnan(r))
    w_clean = w[valid]
    r_clean = r[valid]
    if len(w_clean) < 3:
        raise ValueError("Fewer than 3 valid non-NaN pairs available.")

    pearson_r, pearson_p = stats.pearsonr(w_clean, r_clean)
    spearman_rho, spearman_p = stats.spearmanr(w_clean, r_clean)
    r_squared = float(pearson_r ** 2)

    is_decoupled = bool(abs(pearson_r) < decoupling_r_threshold or (pearson_r < 0 and pearson_p >= alpha))

    if abs(pearson_r) >= 0.60 and pearson_p < alpha:
        interp = (
            f"Statistically significant association (r = {pearson_r:+.3f}, p = {pearson_p:.4f}); "
            f"correlational evidence only (does not establish causation)."
        )
    elif is_decoupled:
        interp = (
            f"Weak / non-significant association (r = {pearson_r:+.3f}, p = {pearson_p:.4f}, R² = {r_squared:.3f}). "
            f"No linear statistical link detected at alpha = {alpha}; causal mechanisms remain untested."
        )
    else:
        interp = (
            f"Moderate non-significant association (r = {pearson_r:+.3f}, p = {pearson_p:.4f}). "
            f"Sample size n={len(w_clean)} limits statistical power."
        )

    return {
        "pearson_r": float(pearson_r),
        "pearson_p_value": float(pearson_p),
        "spearman_rho": float(spearman_rho),
        "spearman_p_value": float(spearman_p),
        "r_squared": float(r_squared),
        "decoupling_detected": is_decoupled,
        "n_years": int(len(w_clean)),
        "scientific_interpretation": interp,
    }


def compute_multivariate_climate_analysis(
    water_series: Union[List[float], np.ndarray],
    climate_variables: Dict[str, Union[List[float], np.ndarray]],
    alpha: float = 0.05,
) -> Dict[str, Any]:
    """
    Evaluate pairwise Pearson/Spearman correlations and multiple OLS regression
    with degrees of freedom, 95% coefficient CIs, VIF multicollinearity,
    Durbin-Watson autocorrelation, and Shapiro-Wilk residual normality tests.
    """
    y = np.asarray(water_series, dtype=np.float64)
    var_names = list(climate_variables.keys())
    if not var_names:
        raise ValueError("climate_variables must not be empty.")

    X_cols = [np.asarray(climate_variables[k], dtype=np.float64) for k in var_names]
    X = np.column_stack(X_cols)
    valid = ~np.isnan(y) & ~np.any(np.isnan(X), axis=1)
    y_c = y[valid]
    X_c = X[valid]
    n = len(y_c)
    p = X_c.shape[1]

    pairwise = {}
    for idx, name in enumerate(var_names):
        pr, pp = stats.pearsonr(y_c, X_c[:, idx])
        sr, sp = stats.spearmanr(y_c, X_c[:, idx])
        pairwise[name] = {
            "pearson_r": round(float(pr), 4),
            "pearson_p_value": round(float(pp), 4),
            "spearman_rho": round(float(sr), 4),
            "spearman_p_value": round(float(sp), 4),
            "r_squared": round(float(pr ** 2), 4),
            "n_samples": int(n),
            "significant": bool(pp < alpha),
        }

    regression = {}
    if n > p + 1:
        X_design = np.column_stack([np.ones(n), X_c])
        beta, _, _, _ = np.linalg.lstsq(X_design, y_c, rcond=None)
        y_hat = X_design @ beta
        residuals = y_c - y_hat
        ss_res = float(np.sum(residuals ** 2))
        ss_tot = float(np.sum((y_c - np.mean(y_c)) ** 2))
        df_model = p
        df_resid = n - p - 1

        r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 0.0
        adj_r2 = 1.0 - (1.0 - r2) * (n - 1) / df_resid
        ms_reg = (ss_tot - ss_res) / df_model
        ms_res = ss_res / df_resid
        f_stat = ms_reg / ms_res if ms_res > 0 else 0.0
        f_p = float(1.0 - stats.f.cdf(f_stat, df_model, df_resid))

        # Coefficient SEs & 95% CIs
        cov_beta = ms_res * np.linalg.pinv(X_design.T @ X_design)
        se_beta = np.sqrt(np.maximum(np.diag(cov_beta), 0.0))
        t_crit = float(stats.t.ppf(1.0 - alpha / 2.0, df=df_resid))

        ci_95 = {}
        coef_p = {}
        for idx, name in enumerate(var_names):
            b_j = float(beta[idx + 1])
            se_j = float(se_beta[idx + 1])
            ci_95[name] = [round(b_j - t_crit * se_j, 3), round(b_j + t_crit * se_j, 3)]
            t_j = b_j / se_j if se_j > 0 else 0.0
            coef_p[name] = round(float(2.0 * (1.0 - stats.t.cdf(abs(t_j), df=df_resid))), 4)

        # VIF per predictor
        vif = {}
        for idx, name in enumerate(var_names):
            if p == 1:
                vif[name] = 1.0
            else:
                other = np.delete(X_c, idx, axis=1)
                Xd_o = np.column_stack([np.ones(n), other])
                b_o, _, _, _ = np.linalg.lstsq(Xd_o, X_c[:, idx], rcond=None)
                res_o = X_c[:, idx] - (Xd_o @ b_o)
                sst_o = float(np.sum((X_c[:, idx] - np.mean(X_c[:, idx])) ** 2))
                r2_o = 1.0 - float(np.sum(res_o ** 2)) / sst_o if sst_o > 0 else 0.0
                vif[name] = round(float(1.0 / max(1e-6, 1.0 - r2_o)), 3)

        # Residual diagnostics: Durbin-Watson & Shapiro-Wilk
        dw = float(np.sum(np.diff(residuals) ** 2) / ss_res) if ss_res > 0 else 2.0
        sw_stat, sw_p = stats.shapiro(residuals) if n >= 3 else (1.0, 1.0)

        y_std = np.std(y_c, ddof=1)
        std_betas = {
            name: (round(float(beta[i + 1] * (np.std(X_c[:, i], ddof=1) / y_std)), 4) if y_std > 0 else 0.0)
            for i, name in enumerate(var_names)
        }

        regression = {
            "n_samples": n,
            "df_model": df_model,
            "df_resid": df_resid,
            "r_squared": round(float(r2), 4),
            "adjusted_r_squared": round(float(adj_r2), 4),
            "f_statistic": round(float(f_stat), 4),
            "f_p_value": round(float(f_p), 4),
            "intercept": round(float(beta[0]), 2),
            "coefficients": {name: round(float(beta[i + 1]), 4) for i, name in enumerate(var_names)},
            "coefficient_95_ci": ci_95,
            "coefficient_p_values": coef_p,
            "standardized_betas": std_betas,
            "vif_multicollinearity": vif,
            "diagnostics": {
                "durbin_watson": round(dw, 4),
                "shapiro_wilk_stat": round(float(sw_stat), 4),
                "shapiro_wilk_p": round(float(sw_p), 4),
                "residuals_normal_at_05": bool(sw_p >= alpha),
            },
            "climate_model_significant": bool(f_p < alpha),
            "statistical_power_note": (
                f"Small-sample OLS (n={n}, df_resid={df_resid}); correlation/regression results "
                "indicate linear association only and do not establish physical causality."
            ),
        }

    return {
        "n_samples": n,
        "pairwise_correlations": pairwise,
        "multiple_ols_regression": regression,
    }

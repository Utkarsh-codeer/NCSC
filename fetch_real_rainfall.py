"""
=============================================================================
JalDrishti — Real Kanpur Meteorological Fetcher (Module H1-H7)
=============================================================================
SOURCE: NASA POWER API (https://power.larc.nasa.gov) — MERRA-2 / GMAO Reanalysis
  - Point query at Moti Jheel, Kanpur (26.4761°N, 80.3141°E); underlying grid ~0.5° x 0.625°
  - Parameters: PRECTOTCORR (mm/day), T2M, T2M_MAX, T2M_MIN (°C), RH2M (%)
  - Computes multiple antecedent precipitation windows:
      • JJAS (Jun–Sep): Primary summer monsoon total (mm)
      • JAS  (Jul–Sep): Peak/late monsoon total (mm)
      • ON   (Oct–Nov): Post-monsoon transitional rainfall (mm)
      • HYDRO_YEAR (Dec_{t-1}–Nov_t): 12-month hydrologic cycle total (mm)
OUTPUTS:
  - data/raw/kanpur_real_monsoon_rainfall.csv
  - data/raw/kanpur_real_monsoon_rainfall.json
=============================================================================
"""

import csv
import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

import numpy as np

from jaldrishti.config import load_config

MONTH_DAYS = {
    1: 31, 2: 28, 3: 31, 4: 30, 5: 31, 6: 30,
    7: 31, 8: 31, 9: 30, 10: 31, 11: 30, 12: 31,
}
PRE_MONSOON_MONTHS = [3, 4, 5]
MONSOON_MONTHS = [6, 7, 8, 9]
LATE_MONSOON_MONTHS = [7, 8, 9]
POST_TRANS_MONTHS = [10, 11]
POST_MONSOON_MONTHS = [10, 11, 12]

OUTPUT_DIR = Path("data/raw")
OUTPUT_CSV = OUTPUT_DIR / "kanpur_real_monsoon_rainfall.csv"
OUTPUT_JSON = OUTPUT_DIR / "kanpur_real_monsoon_rainfall.json"


def _is_leap(year: int) -> bool:
    return (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0)


def _valid(val: Any) -> bool:
    return val is not None and float(val) > -900.0


def fetch_nasa_power_meteorology(lat: float, lon: float, start_year: int = 2015, end_year: int = 2026) -> Dict[str, Any]:
    """Fetch 2015–2026 monthly precipitation, temperature, and RH from NASA POWER (2015 supports Dec_2015 hydro-year)."""
    params = {
        "parameters": "PRECTOTCORR,T2M,T2M_MAX,T2M_MIN,RH2M",
        "community": "RE",
        "longitude": lon,
        "latitude": lat,
        "start": start_year,
        "end": end_year,
        "format": "JSON",
    }
    url = "https://power.larc.nasa.gov/api/temporal/monthly/point?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "JalDrishti-Research/3.0"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    cfg = load_config("config.yaml")
    lat, lon = cfg.site.latitude, cfg.site.longitude
    start_year = int(cfg.remote_sensing.start_date[:4])
    end_year = int(cfg.remote_sensing.end_date[:4])
    years = list(range(start_year, end_year + 1))

    print("=" * 74)
    print("  JalDrishti — Fetching NASA POWER MERRA-2 Meteorology (Module H)")
    print("=" * 74)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    raw_data = fetch_nasa_power_meteorology(lat, lon, start_year - 1, end_year)
    props = raw_data.get("properties", {}).get("parameter", {})

    prec = props.get("PRECTOTCORR", {})
    t2m = props.get("T2M", {})
    tmax = props.get("T2M_MAX", {})
    tmin = props.get("T2M_MIN", {})
    rh2m = props.get("RH2M", {})
    if not prec:
        raise RuntimeError("No PRECTOTCORR data found in NASA POWER response.")

    # Pre-compute monthly precipitation in mm across 2015–2026
    monthly_mm: Dict[str, float] = {}
    for yr in range(start_year - 1, end_year + 1):
        for m in range(1, 13):
            key = f"{yr}{m:02d}"
            pv = prec.get(key)
            if _valid(pv):
                days = 29 if (m == 2 and _is_leap(yr)) else MONTH_DAYS[m]
                monthly_mm[key] = round(float(pv) * days, 2)

    annual_results: Dict[int, Dict[str, Any]] = {}
    for yr in years:
        jjas_vals = [monthly_mm[f"{yr}{m:02d}"] for m in MONSOON_MONTHS if f"{yr}{m:02d}" in monthly_mm]
        jas_vals = [monthly_mm[f"{yr}{m:02d}"] for m in LATE_MONSOON_MONTHS if f"{yr}{m:02d}" in monthly_mm]
        on_vals = [monthly_mm[f"{yr}{m:02d}"] for m in POST_TRANS_MONTHS if f"{yr}{m:02d}" in monthly_mm]
        hydro_keys = [f"{yr - 1}12"] + [f"{yr}{m:02d}" for m in range(1, 12)]
        hydro_vals = [monthly_mm[k] for k in hydro_keys if k in monthly_mm]

        def _season_mean(param_dict, months):
            vals = [float(param_dict[f"{yr}{m:02d}"]) for m in months if _valid(param_dict.get(f"{yr}{m:02d}"))]
            return round(float(np.mean(vals)), 2) if vals else None

        jjas_total = round(float(sum(jjas_vals)), 2) if len(jjas_vals) == 4 else None
        jas_total = round(float(sum(jas_vals)), 2) if len(jas_vals) == 3 else None
        on_total = round(float(sum(on_vals)), 2) if len(on_vals) == 2 else None
        hydro_total = round(float(sum(hydro_vals)), 2) if len(hydro_vals) == 12 else None

        annual_results[yr] = {
            "year": yr,
            "jjas_monsoon_total_mm": jjas_total,
            "jas_late_monsoon_mm": jas_total,
            "on_post_trans_mm": on_total,
            "hydro_year_dec_nov_mm": hydro_total,
            "pre_monsoon_temp_c": _season_mean(t2m, PRE_MONSOON_MONTHS),
            "jjas_mean_temp_c": _season_mean(t2m, MONSOON_MONTHS),
            "post_monsoon_temp_c": _season_mean(t2m, POST_MONSOON_MONTHS),
            "post_monsoon_tmax_c": _season_mean(tmax, POST_MONSOON_MONTHS),
            "post_monsoon_tmin_c": _season_mean(tmin, POST_MONSOON_MONTHS),
            "pre_monsoon_rh_pct": _season_mean(rh2m, PRE_MONSOON_MONTHS),
            "jjas_mean_rh_pct": _season_mean(rh2m, MONSOON_MONTHS),
            "post_monsoon_rh_pct": _season_mean(rh2m, POST_MONSOON_MONTHS),
            "jjas_valid_months": len(jjas_vals),
            "hydro_valid_months": len(hydro_vals),
            "monthly_prec_mm": {f"{yr}{m:02d}": monthly_mm.get(f"{yr}{m:02d}") for m in range(1, 13)},
            "status": "MEASURED_NASA_POWER" if len(jjas_vals) == 4 else "PARTIAL",
        }
        print(
            f"  • {yr}: JJAS={jjas_total} mm | JAS={jas_total} mm | ON={on_total} mm | "
            f"HydroYr={hydro_total} mm | T2M(JJAS)={annual_results[yr]['jjas_mean_temp_c']}°C"
        )

    fieldnames = [
        "year", "jjas_monsoon_total_mm", "jas_late_monsoon_mm", "on_post_trans_mm",
        "hydro_year_dec_nov_mm", "pre_monsoon_temp_c", "jjas_mean_temp_c",
        "post_monsoon_temp_c", "pre_monsoon_rh_pct", "jjas_mean_rh_pct",
        "post_monsoon_rh_pct", "status", "data_source",
    ]
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for yr in years:
            row = {k: annual_results[yr][k] for k in fieldnames[:-1]}
            row["data_source"] = "NASA POWER MERRA-2 (PRECTOTCORR, T2M, T2M_MAX, T2M_MIN, RH2M)"
            writer.writerow(row)

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump({
            "metadata": {
                "project": "JalDrishti — Real Meteorological Retrieval",
                "api": "NASA POWER API (https://power.larc.nasa.gov)",
                "source_product": "MERRA-2 / GMAO (~0.5 deg x 0.625 deg grid)",
                "location": {"lat": lat, "lon": lon, "name": cfg.site.district},
                "units": {"PRECTOTCORR": "mm", "T2M": "degC", "RH2M": "%"},
                "generated_at": datetime.now(timezone.utc).isoformat(),
            },
            "annual_meteorology": annual_results,
        }, f, indent=2)

    print(f"  ✓ Saved CSV : {OUTPUT_CSV}")
    print(f"  ✓ Saved JSON: {OUTPUT_JSON}")
    print("=" * 74)


if __name__ == "__main__":
    main()

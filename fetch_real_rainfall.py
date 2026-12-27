"""
=============================================================================
JalDrishti — Real Kanpur Meteorological Fetcher (NASA POWER MERRA-2 API)
=============================================================================
SOURCE: NASA POWER API (https://power.larc.nasa.gov)
  - Global MERRA-2 / GMAO meteorological reanalysis
  - Parameters fetched for Kanpur (26.4761°N, 80.3141°E), 2016–2026:
      • PRECTOTCORR : Bias-corrected precipitation (mm/day → seasonal/annual mm)
      • T2M         : 2-meter Air Temperature (°C)
      • T2M_MAX     : Monthly mean daily max temperature (°C)
      • T2M_MIN     : Monthly mean daily min temperature (°C)
      • RH2M        : 2-meter Relative Humidity (%)
OUTPUTS:
  data/raw/kanpur_real_monsoon_rainfall.csv
  data/raw/kanpur_real_monsoon_rainfall.json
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
POST_MONSOON_MONTHS = [10, 11, 12]

OUTPUT_DIR = Path("data/raw")
OUTPUT_CSV = OUTPUT_DIR / "kanpur_real_monsoon_rainfall.csv"
OUTPUT_JSON = OUTPUT_DIR / "kanpur_real_monsoon_rainfall.json"


def _is_leap(year: int) -> bool:
    return (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0)


def fetch_nasa_power_meteorology(lat: float, lon: float, start_year: int = 2016, end_year: int = 2026) -> Dict[str, Any]:
    """Fetch monthly precipitation, temperature, and relative humidity from NASA POWER."""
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
    req = urllib.request.Request(url, headers={"User-Agent": "JalDrishti-Research/2.1"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _valid(val: Any) -> bool:
    return val is not None and float(val) > -900.0


def main() -> None:
    cfg = load_config("config.yaml")
    lat = cfg.site.latitude
    lon = cfg.site.longitude
    start_year = int(cfg.remote_sensing.start_date[:4])
    end_year = int(cfg.remote_sensing.end_date[:4])
    years = list(range(start_year, end_year + 1))

    print("=" * 74)
    print("  JalDrishti — Fetching Real Kanpur Meteorology (NASA POWER MERRA-2)")
    print(f"  Location: {lat}°N, {lon}°E | Period: {start_year}–{end_year}")
    print("=" * 74)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    raw_data = fetch_nasa_power_meteorology(lat, lon, start_year, end_year)
    props = raw_data.get("properties", {}).get("parameter", {})

    prec = props.get("PRECTOTCORR", {})
    t2m = props.get("T2M", {})
    tmax = props.get("T2M_MAX", {})
    tmin = props.get("T2M_MIN", {})
    rh2m = props.get("RH2M", {})

    if not prec:
        raise RuntimeError("No PRECTOTCORR data found in NASA POWER response.")

    annual_results: Dict[int, Dict[str, Any]] = {}

    for yr in years:
        jjas_mm = 0.0
        jjas_valid_months = 0
        ann_mm = 0.0
        ann_valid_months = 0
        pre_t, jjas_t, post_t, ann_t = [], [], [], []
        pre_rh, jjas_rh, post_rh, ann_rh = [], [], [], []
        monthly_prec = {}

        for m in range(1, 13):
            key = f"{yr}{m:02d}"
            days = 29 if (m == 2 and _is_leap(yr)) else MONTH_DAYS[m]
            pv = prec.get(key)
            if _valid(pv):
                mm_val = float(pv) * days
                monthly_prec[f"month_{m:02d}"] = round(mm_val, 2)
                ann_mm += mm_val
                ann_valid_months += 1
                if m in MONSOON_MONTHS:
                    jjas_mm += mm_val
                    jjas_valid_months += 1

            tv = t2m.get(key)
            if _valid(tv):
                t_val = float(tv)
                ann_t.append(t_val)
                if m in PRE_MONSOON_MONTHS:
                    pre_t.append(t_val)
                elif m in MONSOON_MONTHS:
                    jjas_t.append(t_val)
                elif m in POST_MONSOON_MONTHS:
                    post_t.append(t_val)

            rv = rh2m.get(key)
            if _valid(rv):
                r_val = float(rv)
                ann_rh.append(r_val)
                if m in PRE_MONSOON_MONTHS:
                    pre_rh.append(r_val)
                elif m in MONSOON_MONTHS:
                    jjas_rh.append(r_val)
                elif m in POST_MONSOON_MONTHS:
                    post_rh.append(r_val)

        if jjas_valid_months == 4:
            status = "MEASURED_NASA_POWER"
            jjas_out = round(jjas_mm, 2)
        else:
            status = f"PARTIAL_JJAS_{jjas_valid_months}_OF_4"
            jjas_out = round(jjas_mm, 2) if jjas_valid_months > 0 else None

        annual_results[yr] = {
            "year": yr,
            "jjas_total_mm": jjas_out,
            "annual_total_mm": round(ann_mm, 2) if ann_valid_months >= 11 else None,
            "annual_valid_months": ann_valid_months,
            "pre_monsoon_temp_c": round(float(np.mean(pre_t)), 2) if pre_t else None,
            "jjas_mean_temp_c": round(float(np.mean(jjas_t)), 2) if jjas_t else None,
            "post_monsoon_temp_c": round(float(np.mean(post_t)), 2) if post_t else None,
            "annual_mean_temp_c": round(float(np.mean(ann_t)), 2) if ann_t else None,
            "pre_monsoon_rh_pct": round(float(np.mean(pre_rh)), 2) if pre_rh else None,
            "jjas_mean_rh_pct": round(float(np.mean(jjas_rh)), 2) if jjas_rh else None,
            "post_monsoon_rh_pct": round(float(np.mean(post_rh)), 2) if post_rh else None,
            "monthly_breakdown_mm": monthly_prec,
            "status": status,
        }
        print(
            f"  • {yr}: JJAS={jjas_out:.1f} mm ({status}) | "
            f"T2M(JJAS)={annual_results[yr]['jjas_mean_temp_c']}°C | "
            f"RH2M(Post)={annual_results[yr]['post_monsoon_rh_pct']}%"
        )

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "year",
            "jjas_monsoon_total_mm",
            "annual_total_mm",
            "pre_monsoon_temp_c",
            "jjas_mean_temp_c",
            "post_monsoon_temp_c",
            "pre_monsoon_rh_pct",
            "jjas_mean_rh_pct",
            "post_monsoon_rh_pct",
            "status",
            "data_source",
        ])
        for yr in years:
            r = annual_results[yr]
            writer.writerow([
                yr,
                r["jjas_total_mm"],
                r["annual_total_mm"],
                r["pre_monsoon_temp_c"],
                r["jjas_mean_temp_c"],
                r["post_monsoon_temp_c"],
                r["pre_monsoon_rh_pct"],
                r["jjas_mean_rh_pct"],
                r["post_monsoon_rh_pct"],
                r["status"],
                "NASA POWER MERRA-2 (PRECTOTCORR, T2M, RH2M)",
            ])

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump({
            "metadata": {
                "project": "JalDrishti — Real Meteorological Retrieval",
                "api": "NASA POWER API (https://power.larc.nasa.gov)",
                "location": {"lat": lat, "lon": lon, "name": cfg.site.district},
                "parameters": ["PRECTOTCORR", "T2M", "T2M_MAX", "T2M_MIN", "RH2M"],
                "generated_at": datetime.now(timezone.utc).isoformat(),
            },
            "annual_meteorology": annual_results,
        }, f, indent=2)

    print(f"\n  ✓ Saved CSV : {OUTPUT_CSV}")
    print(f"  ✓ Saved JSON: {OUTPUT_JSON}")
    print("=" * 74)


if __name__ == "__main__":
    main()

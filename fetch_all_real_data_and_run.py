#!/usr/bin/env python3
"""
=============================================================================
JalDrishti — MASTER REAL DATA ORCHESTRATOR & VERIFICATION SUITE
=============================================================================
End-to-end execution of the production JalDrishti pipeline on real data:
  Step 1: Fetch NASA POWER MERRA-2 Meteorology (PRECTOTCORR, T2M, RH2M)
  Step 2: Fetch Authoritative OSM Twin-Reservoir Boundary (GeoJSON + GPX)
  Step 3: Extract Multi-Band, Polygon-Clipped Seasonal Sentinel-2 L2A Composites
          + JRC GSW + USGS Landsat C2 L2 Cross-Sensor Validation
  Step 4: Evaluate Multi-Spectral Random Forest & YOLOv8s-Seg on Moti Jheel
  Step 5: Run Statistical & Causal Suite (Hamed-Rao MK, Seasonal MK, Pettitt)
  Step 6: Generate 300 DPI Data-Driven Scientific Figures
  Step 7: Compile RESULTS/ Hub & Submission Package
  Step 8: Run Automated Unit & Integration Tests
=============================================================================
"""

import subprocess
import sys
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent


def run_step(description: str, cmd_args: list) -> bool:
    print(f"\n▶ [{datetime.now().strftime('%H:%M:%S')}] {description}...")
    result = subprocess.run(cmd_args, cwd=str(PROJECT_ROOT))
    if result.returncode != 0:
        print(f"  ✗ Step failed with exit code {result.returncode}")
        return False
    print("  ✓ Complete.")
    return True


def main() -> None:
    print("=" * 78)
    print("  JALDRISHTI (जलदृष्टि) — PRODUCTION END-TO-END PIPELINE")
    print("=" * 78)

    steps = [
        ("Step 1/8: Fetch NASA POWER Meteorology (2016–2026)", [sys.executable, "fetch_real_rainfall.py"]),
        ("Step 2/8: Fetch OSM Twin-Compartment Boundary", [sys.executable, "fetch_lake_boundary_osm.py"]),
        ("Step 3/8: Extract Sentinel-2 Seasonal Composites + JRC/Landsat Cross-Val", [sys.executable, "fetch_real_water_areas.py"]),
        ("Step 4/8: Evaluate Random Forest & YOLOv8s-Seg on Moti Jheel", [sys.executable, "evaluate_ml_models.py"]),
        ("Step 5/8: Run Statistical, Change-Point & Climate Regression Suite", [sys.executable, "run_real_data_analysis.py"]),
        ("Step 6/8: Generate Data-Driven Scientific Charts", [sys.executable, "generate_scientific_charts.py"]),
        ("Step 7/8: Compile Complete Results & Submission Packages", [sys.executable, "jaldrishti_complete_run.py"]),
        ("Step 8/8: Run Automated Verification Test Suite", [sys.executable, "-m", "pytest", "tests/", "-v"]),
    ]

    for desc, cmd in steps:
        ok = run_step(desc, cmd)
        if not ok:
            sys.exit(1)

    run_step("Bonus: Compile RESULTS/ Hub PDFs & Dossiers", [sys.executable, "generate_results_hub.py"])
    print("\n" + "=" * 78)
    print("  ✓ ALL PRODUCTION PIPELINES & TESTS COMPLETED SUCCESSFULLY")
    print("=" * 78)


if __name__ == "__main__":
    main()

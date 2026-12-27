#!/usr/bin/env python3
"""
=============================================================================
JalDrishti — Master Reproducible Research Pipeline Entrypoint (Module A)
=============================================================================
Single documented CLI entrypoint with:
  - Fail-fast subprocess execution (never masks errors)
  - Structured logging to console and logs/run_<run_id>.log
  - Git commit, config SHA-256, input/output checksums & provenance manifest
  - Clean-run support (--clean) and offline reproduction (--skip-fetch)

Usage:
  ./venv/bin/python run_pipeline.py                # Full end-to-end fetch + analysis
  ./venv/bin/python run_pipeline.py --skip-fetch   # Offline reproduction from cached data
  ./venv/bin/python run_pipeline.py --clean --skip-fetch
=============================================================================
"""

import argparse
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from jaldrishti.provenance import (
    build_provenance_manifest,
    configure_logger,
    write_checksum_file,
)

REPO_ROOT = Path(__file__).resolve().parent


def run_stage(name: str, cmd: List[str], logger) -> Dict[str, Any]:
    t0 = time.time()
    logger.info("START stage=%s cmd=%s", name, " ".join(cmd))
    res = subprocess.run(cmd, cwd=str(REPO_ROOT))
    elapsed = round(time.time() - t0, 2)
    if res.returncode != 0:
        logger.error("FAILED stage=%s exit_code=%d elapsed=%.2fs", name, res.returncode, elapsed)
        raise RuntimeError(f"Pipeline stage '{name}' failed with exit code {res.returncode}.")
    logger.info("DONE stage=%s elapsed=%.2fs", name, elapsed)
    return {"stage": name, "command": cmd, "returncode": 0, "elapsed_seconds": elapsed}


def main() -> None:
    parser = argparse.ArgumentParser(description="JalDrishti Master Reproducible Pipeline")
    parser.add_argument("--skip-fetch", action="store_true", help="Skip remote API downloads and run from cached data")
    parser.add_argument("--clean", action="store_true", help="Clean generated outputs/ before running")
    args = parser.parse_args()

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    log_path = REPO_ROOT / "logs" / f"run_{run_id}.log"
    logger = configure_logger("jaldrishti.pipeline", log_path=log_path)

    if args.clean:
        logger.info("Cleaning outputs/ directory before clean run...")
        out_root = REPO_ROOT / "outputs"
        if out_root.exists():
            for sub in ("figures", "tables", "reports", "manifests"):
                p = out_root / sub
                if p.exists():
                    shutil.rmtree(p)
                p.mkdir(parents=True, exist_ok=True)

    py = sys.executable
    stages: List[tuple[str, List[str]]] = []
    if not args.skip_fetch:
        stages.extend([
            ("fetch_osm_boundary", [py, "fetch_lake_boundary_osm.py"]),
            ("fetch_nasa_meteorology", [py, "fetch_real_rainfall.py"]),
            ("fetch_multisensor_satellites", [py, "fetch_real_water_areas.py"]),
        ])
    stages.extend([
        ("evaluate_ml_and_validation", [py, "evaluate_ml_models.py"]),
        ("run_statistical_analysis", [py, "run_real_data_analysis.py"]),
        ("generate_cartographic_figures", [py, "generate_scientific_charts.py"]),
        ("run_verification_tests", [py, "-m", "pytest", "tests/", "-v"]),
    ])

    step_records: List[Dict[str, Any]] = []
    status = "SUCCESS"
    try:
        for name, cmd in stages:
            step_records.append(run_stage(name, cmd, logger))
    except Exception as exc:
        status = "FAILED"
        logger.exception("Pipeline aborted: %s", exc)
        # Write failure manifest explicitly so failures can never masquerade as success (Module A9)
        manifest_dir = REPO_ROOT / "outputs" / "manifests"
        manifest_dir.mkdir(parents=True, exist_ok=True)
        manifest = build_provenance_manifest(
            REPO_ROOT, REPO_ROOT / "config.yaml", [], [], step_records, run_id, status
        )
        with open(manifest_dir / "run_manifest.json", "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)
        sys.exit(1)

    input_files = [
        REPO_ROOT / "data" / "ground_truth" / "moti_jheel_osm_boundary.geojson",
        REPO_ROOT / "data" / "ground_truth" / "moti_jheel_osm_data.json",
        REPO_ROOT / "data" / "raw" / "kanpur_real_monsoon_rainfall.csv",
        REPO_ROOT / "data" / "raw" / "moti_jheel_real_areas.csv",
        REPO_ROOT / "data" / "interim" / "sentinel2_acquisition_inventory.json",
        REPO_ROOT / "data" / "processed" / "moti_jheel_seasonal_composites.npz",
        REPO_ROOT / "data" / "processed" / "independent_reference_layers.npz",
        REPO_ROOT / "data" / "processed" / "cross_sensor_validation.json",
    ]
    output_files = sorted([
        p for p in (REPO_ROOT / "outputs").rglob("*")
        if p.is_file() and "manifests" not in p.parts
    ]) + sorted((REPO_ROOT / "data" / "validation").glob("*"))

    manifest_dir = REPO_ROOT / "outputs" / "manifests"
    manifest_dir.mkdir(parents=True, exist_ok=True)
    write_checksum_file(input_files, manifest_dir / "input_checksums.sha256", REPO_ROOT)
    manifest = build_provenance_manifest(
        REPO_ROOT, REPO_ROOT / "config.yaml", input_files, output_files, step_records, run_id, status
    )
    with open(manifest_dir / "run_manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    logger.info("Pipeline completed cleanly. Manifest saved to outputs/manifests/run_manifest.json")


if __name__ == "__main__":
    main()


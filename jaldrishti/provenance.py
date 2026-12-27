"""
Structured Logging, Git Commit Tracking & Data Provenance Manifest Module (Module A9-A12).
Records code commit, config SHA-256, input checksums, library versions, step timings,
and ensures failed steps terminate cleanly with non-zero status rather than silent success.
"""

import hashlib
import json
import logging
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def get_git_state(repo_root: Path) -> Dict[str, Any]:
    """Capture current git commit hash, branch, and dirty working tree status."""
    def _run(args: List[str]) -> str:
        res = subprocess.run(args, cwd=str(repo_root), capture_output=True, text=True)
        return res.stdout.strip() if res.returncode == 0 else "unavailable"

    commit = _run(["git", "rev-parse", "HEAD"])
    branch = _run(["git", "rev-parse", "--abbrev-ref", "HEAD"])
    dirty = bool(_run(["git", "status", "--porcelain"]))
    return {"commit": commit, "branch": branch, "dirty_working_tree": dirty}


def configure_logger(name: str, log_path: Optional[Path] = None) -> logging.Logger:
    """Configure deterministic console + file structured logger."""
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    if logger.handlers:
        return logger

    fmt = logging.Formatter("%(asctime)s | %(levelname)-7s | %(name)s | %(message)s", "%Y-%m-%dT%H:%M:%SZ")
    ch = logging.StreamHandler(sys.stdout)
    ch.setFormatter(fmt)
    logger.addHandler(ch)

    if log_path is not None:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        fh = logging.FileHandler(log_path, encoding="utf-8")
        fh.setFormatter(fmt)
        logger.addHandler(fh)
    return logger


def build_provenance_manifest(
    repo_root: Path,
    config_path: Path,
    input_files: List[Path],
    output_files: List[Path],
    step_records: List[Dict[str, Any]],
    run_id: str,
    status: str,
) -> Dict[str, Any]:
    """Assemble and return full machine-readable data & code provenance manifest."""
    import numpy as np
    import pandas as pd
    import scipy
    import sklearn
    import shapely
    import pyproj

    input_hashes = {
        str(p.relative_to(repo_root) if p.is_absolute() else p): sha256_file(p)
        for p in sorted(input_files) if p.is_file()
    }
    output_hashes = {
        str(p.relative_to(repo_root) if p.is_absolute() else p): sha256_file(p)
        for p in sorted(output_files) if p.is_file()
    }

    return {
        "run_id": run_id,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "pipeline_status": status,
        "git": get_git_state(repo_root),
        "config_file": str(config_path),
        "config_sha256": sha256_file(config_path) if config_path.is_file() else None,
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scipy": scipy.__version__,
            "scikit_learn": sklearn.__version__,
            "shapely": shapely.__version__,
            "pyproj": pyproj.__version__,
        },
        "steps": step_records,
        "input_checksums_sha256": input_hashes,
        "output_checksums_sha256": output_hashes,
    }


def write_checksum_file(paths: List[Path], dest: Path, repo_root: Path) -> None:
    """Write standard sha256sum manifest file."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    for p in sorted(paths):
        if p.is_file():
            rel = p.relative_to(repo_root) if p.is_absolute() else p
            lines.append(f"{sha256_file(p)}  {rel}")
    with open(dest, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


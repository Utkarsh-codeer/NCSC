"""
=============================================================================
JalDrishti — Independent Validation, RF-AWEI Resolution & Exploratory YOLO
(Modules E, F, I, J)
=============================================================================
Reads:
  - data/processed/moti_jheel_seasonal_composites.npz
  - data/processed/independent_reference_layers.npz
Outputs:
  - data/validation/stratified_reference_protocol.csv & .geojson
  - outputs/reports/ML_AND_VALIDATION_AUDIT.json
=============================================================================
"""

import json
import warnings
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from jaldrishti.config import load_config
from jaldrishti.validation.independent_validation import (
    evaluate_against_independent_products,
    evaluate_yolo_exploratory,
    generate_stratified_reference_protocol,
    resolve_rf_awei_and_train_independent_rf,
)

warnings.filterwarnings("ignore")

S2_NPZ = Path("data/processed/moti_jheel_seasonal_composites.npz")
REF_NPZ = Path("data/processed/independent_reference_layers.npz")
VAL_DIR = Path("data/validation")
OUT_JSON = Path("outputs/reports/ML_AND_VALIDATION_AUDIT.json")


def main() -> None:
    cfg = load_config("config.yaml")
    if not S2_NPZ.is_file() or not REF_NPZ.is_file():
        raise FileNotFoundError("Missing processed .npz files. Run fetch_real_water_areas.py first.")

    s2_npz = np.load(S2_NPZ, allow_pickle=False)
    ref_npz = np.load(REF_NPZ, allow_pickle=False)

    print("=" * 78)
    print("  JalDrishti — Independent Validation & RF-AWEI Resolution (Modules E, F, I)")
    print("=" * 78)

    # 1. Stratified reference sampling protocol (n=300)
    strat = generate_stratified_reference_protocol(s2_npz, VAL_DIR, seed=cfg.random_seed, samples_per_stratum=75)
    print(f"  ✓ Stratified validation protocol: {strat['total_points']} points -> {strat['csv_path']}")

    # 2. Resolve RF-AWEI discrepancy & retrain RF on independent WorldCover 2020 labels
    rf_res = resolve_rf_awei_and_train_independent_rf(s2_npz, ref_npz, seed=cfg.random_seed)
    rf_model = rf_res.pop("rf_model")
    diag = rf_res["resolution_diagnosis"]
    wc21_m = diag["worldcover_2021_holdout_metrics"]
    print(
        f"  ✓ Independent RF (trained WorldCover 2020, tested WorldCover 2021): "
        f"Acc={wc21_m['accuracy']*100:.2f}%, F1={wc21_m['f1_score']:.4f}, IoU={wc21_m['iou']:.4f}, Kappa={wc21_m['cohen_kappa']:.4f}"
    )

    # 3. Cross-product independent benchmark (WorldCover, IO LULC, Sentinel-1 SAR)
    indep_eval = evaluate_against_independent_products(s2_npz, ref_npz, rf_model)
    io_m = indep_eval["io_lulc_pooled_comparison"]
    print("  ✓ Cross-product agreement vs IO Annual LULC (2017–2023):")
    for k in ("AWEI_sh (clipped to buf10)", "MNDWI (clipped to buf10)", "NDWI (clipped to buf10)", "RF (trained on WorldCover 2020, clipped to buf10)"):
        m = io_m[k]
        print(f"      • {k:<48} IoU={m['iou']} | F1={m['f1_score']} | Kappa={m['cohen_kappa']}")

    s1_m = indep_eval["sentinel1_sar_corroboration"]["AWEI_sh vs Sentinel-1 SAR"]
    print(f"  ✓ Sentinel-1 SAR (VV < -16 dB) vs AWEI_sh (2016–2026): IoU={s1_m['iou']} | F1={s1_m['f1_score']} | Kappa={s1_m['cohen_kappa']}")

    # 4. Exploratory YOLOv8s-Seg audit
    yolo_res = evaluate_yolo_exploratory(s2_npz, ref_npz, Path(cfg.yolo.model_variant))
    agg_y = yolo_res.get("aggregate_vs_awei", {})
    print(f"  ✓ Exploratory YOLOv8s-Seg: Recall={agg_y.get('recall_sensitivity')}, IoU={agg_y.get('iou')} -> {yolo_res.get('status')}")

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump({
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "validation_caveat": (
                "No historical 2016-2026 in-situ field GPS or manual sub-meter photo-interpretation labels exist; "
                "metrics below measure multi-sensor / cross-product corroboration against independent Earth observation products "
                "(ESA WorldCover, IO LULC, Sentinel-1 SAR RTC), NOT ground-truth field validation."
            ),
            "stratified_reference_protocol": strat,
            "rf_awei_resolution": rf_res,
            "independent_product_corroboration": indep_eval,
            "exploratory_yolo_audit": yolo_res,
        }, f, indent=2)

    print(f"  ✓ Saved validation audit: {OUT_JSON}")
    print("=" * 78)


if __name__ == "__main__":
    main()

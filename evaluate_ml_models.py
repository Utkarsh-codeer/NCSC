"""
=============================================================================
JalDrishti — Real-Data Machine Learning & Computer Vision Evaluation Pipeline
=============================================================================
Evaluates water extraction methods on cached Sentinel-2 L2A seasonal composites
(data/processed/moti_jheel_seasonal_composites.npz):
  1. MultiSpectralRandomForest (6 raw BOA reflectance bands: B02, B03, B04, B08, B11, B12):
     - Non-circular design: RF receives ONLY raw reflectance bands (NO derived
       MNDWI/AWEI_sh features) so it cannot trivially memorize threshold rules.
     - Trained on 2016–2021 scenes (pre+post monsoon) and evaluated on ALL valid
       pixels of temporally held-out 2022–2026 scenes (basin + 250m riparian ring)
       against basin-clipped AWEI_sh > 0.0 (shadow-eliminated reference).
  2. YOLOv8s-Seg (models/jaldrishti_90plus_precision_model.pt):
     - Runs genuine inference on real Sentinel-2 RGB crops of Moti Jheel (2016–2026)
       at conf=0.25 and conf=0.50, mapping masks back to the 10m grid.
=============================================================================
"""

import json
import os
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from PIL import Image

from jaldrishti.config import load_config
from jaldrishti.models.random_forest_classifier import MultiSpectralRandomForest
from jaldrishti.preprocessing.spectral_indices import (
    compute_awei_sh,
    compute_mndwi,
    compute_ndwi,
)
from jaldrishti.validation.model_comparison import evaluate_predictions_dict

warnings.filterwarnings("ignore")

NPZ_PATH = Path("data/processed/moti_jheel_seasonal_composites.npz")
OUT_JSON = Path("outputs/reports/ML_EVALUATION.json")


def extract_bands_and_indices(bands_6: np.ndarray) -> Dict[str, np.ndarray]:
    """Given (6, H, W) [B02, B03, B04, B08, B11, B12], return raw 6-band cube (H, W, 6) and indices."""
    b02, b03, b04, b08, b11, b12 = [bands_6[i] for i in range(6)]
    ndwi = compute_ndwi(b03, b08)
    mndwi = compute_mndwi(b03, b11)
    awei = compute_awei_sh(b02, b03, b08, b11, b12)
    cube_6 = np.stack([b02, b03, b04, b08, b11, b12], axis=-1)
    return {
        "cube_6": cube_6,
        "ndwi": ndwi,
        "mndwi": mndwi,
        "awei": awei,
    }


def evaluate_random_forest(npz_data: Any, cfg: Any) -> Dict[str, Any]:
    """Train raw-band Random Forest on 2016–2021 composites and evaluate on ALL held-out 2022–2026 pixels."""
    basin_buf = npz_data["basin_buf_mask"]
    riparian = npz_data["riparian_ring_mask"]
    eval_aoi = basin_buf | riparian

    train_years = list(range(2016, 2022))
    test_years = list(range(2022, 2027))
    seasons = ["pre_monsoon", "post_monsoon"]

    # Training split: balanced interior consensus samples from 2016–2021
    X_tr_parts, y_tr_parts, train_keys = [], [], []
    for yr in train_years:
        for s in seasons:
            key = f"{yr}_{s}_bands"
            if key not in npz_data:
                continue
            feats = extract_bands_and_indices(npz_data[key])
            cube = feats["cube_6"]
            finite = np.all(np.isfinite(cube), axis=-1) & eval_aoi
            water_ref = basin_buf & (feats["awei"] > 0.0) & (feats["mndwi"] > 0.0)
            land_ref = riparian & (feats["awei"] <= 0.0) & (feats["mndwi"] <= 0.0)
            labeled = finite & (water_ref | land_ref)
            X_tr_parts.append(cube[labeled])
            y_tr_parts.append(water_ref[labeled].astype(np.uint8))
            train_keys.append(f"{yr}_{s}")

    X_train_all = np.vstack(X_tr_parts)
    y_train_all = np.concatenate(y_tr_parts)

    rng = np.random.default_rng(cfg.random_seed)
    idx_w = np.where(y_train_all == 1)[0]
    idx_l = np.where(y_train_all == 0)[0]
    n_sample = min(len(idx_w), len(idx_l))
    sel = np.concatenate([
        rng.choice(idx_w, size=n_sample, replace=False),
        rng.choice(idx_l, size=n_sample, replace=False),
    ])
    rng.shuffle(sel)

    # Held-out test split (2022–2026): evaluate on ALL finite pixels in basin_buf | riparian
    X_te_parts, y_te_parts, ndwi_te, mndwi_te, awei_te, test_keys = [], [], [], [], [], []
    for yr in test_years:
        for s in seasons:
            key = f"{yr}_{s}_bands"
            if key not in npz_data:
                continue
            feats = extract_bands_and_indices(npz_data[key])
            cube = feats["cube_6"]
            finite = np.all(np.isfinite(cube), axis=-1) & eval_aoi
            # Reference proxy: basin-clipped AWEI_sh > 0 (eliminates external urban false positives)
            y_ref = (feats["awei"] > 0.0) & basin_buf
            X_te_parts.append(cube[finite])
            y_te_parts.append(y_ref[finite].astype(np.uint8))
            ndwi_te.append((feats["ndwi"][finite] > 0.0).astype(np.uint8))
            mndwi_te.append((feats["mndwi"][finite] > 0.0).astype(np.uint8))
            awei_te.append((feats["awei"][finite] > 0.0).astype(np.uint8))
            test_keys.append(f"{yr}_{s}")

    X_test = np.vstack(X_te_parts)
    y_test = np.concatenate(y_te_parts)

    rf = MultiSpectralRandomForest(
        n_estimators=cfg.random_forest.n_estimators,
        min_samples_split=cfg.random_forest.min_samples_split,
        random_state=cfg.random_seed,
        feature_names=cfg.random_forest.features,
    )
    rf_metrics = rf.fit_with_explicit_split(X_train_all[sel], y_train_all[sel], X_test, y_test)
    rf_pred_test = rf.model.predict(X_test)

    # Benchmark unclipped indices vs raw-band RF across the entire basin + 250m riparian ring
    bench_df = evaluate_predictions_dict(
        y_test,
        {
            "McFeeters NDWI (> 0.0, unclipped)": np.concatenate(ndwi_te),
            "Xu MNDWI (> 0.0, unclipped)": np.concatenate(mndwi_te),
            "AWEI_sh (> 0.0, unclipped)": np.concatenate(awei_te),
            "Multi-Spectral RF (6 raw BOA bands)": rf_pred_test,
        },
    )

    rf_annual_areas = {}
    for yr in range(2016, 2027):
        key = f"{yr}_post_monsoon_bands"
        if key not in npz_data:
            continue
        feats = extract_bands_and_indices(npz_data[key])
        _, m = rf.predict_raster(feats["cube_6"], pixel_area_m2=100.0, valid_mask=basin_buf)
        rf_annual_areas[str(yr)] = m["water_area_m2"]

    return {
        "evaluation_protocol": (
            "Non-circular temporal holdout (Train: 2016-2021 raw 6 BOA bands only; "
            "Test: ALL pixels in basin_buf + 250m riparian ring across 2022-2026 vs basin-clipped AWEI_sh reference)"
        ),
        "train_scenes": train_keys,
        "test_scenes": test_keys,
        "train_samples_balanced": int(len(sel)),
        "test_samples_total": int(len(y_test)),
        "test_water_samples": int((y_test == 1).sum()),
        "test_non_water_samples": int((y_test == 0).sum()),
        "rf_metrics": rf_metrics,
        "benchmark_table": bench_df.to_dict(orient="records"),
        "rf_post_monsoon_areas_m2": rf_annual_areas,
    }


def evaluate_yolo_on_moti_jheel(npz_data: Any, cfg: Any) -> Dict[str, Any]:
    """Run real YOLOv8s-Seg inference on Sentinel-2 RGB crops of Moti Jheel (2016–2026)."""
    model_path = Path(cfg.yolo.model_variant)
    if not model_path.is_file():
        return {"status": "MODEL_WEIGHTS_NOT_FOUND", "path": str(model_path)}

    os.environ["PYTORCH_ENABLE_MPS_FALLBACK"] = "1"
    import torch
    from ultralytics import YOLO

    ckpt = torch.load(str(model_path), map_location="cpu", weights_only=False)
    ckpt_metrics = ckpt.get("train_metrics", {})
    ckpt_args = ckpt.get("train_args", {})

    model = YOLO(str(model_path))
    basin_buf = npz_data["basin_buf_mask"]
    h, w = basin_buf.shape

    per_year_results = []
    all_y_ref = []
    all_y_yolo_25 = []

    for yr in range(2016, 2027):
        key = f"{yr}_post_monsoon_bands"
        if key not in npz_data:
            continue
        feats = extract_bands_and_indices(npz_data[key])
        b02, b03, b04 = [np.nan_to_num(npz_data[key][i], nan=0.0) for i in (0, 1, 2)]
        rgb = np.stack([b04, b03, b02], axis=-1)
        rgb_u8 = np.clip(rgb * 3.5 * 255.0, 0, 255).astype(np.uint8)
        im_640 = Image.fromarray(rgb_u8).resize((640, 640), Image.Resampling.BILINEAR)

        ref_mask = (feats["awei"] > 0.0) & basin_buf

        res_25 = model.predict(im_640, conf=0.25, verbose=False)[0]
        pred_mask_25 = np.zeros((h, w), dtype=np.uint8)
        max_conf = 0.0
        n_det_25 = 0
        if res_25.masks is not None and len(res_25.masks.data) > 0:
            n_det_25 = len(res_25.masks.data)
            max_conf = float(res_25.boxes.conf.cpu().numpy().max())
            combined_640 = np.max(res_25.masks.data.cpu().numpy() > 0.5, axis=0).astype(np.uint8)
            resized = np.array(
                Image.fromarray(combined_640 * 255).resize((w, h), Image.Resampling.NEAREST)
            ) > 127
            pred_mask_25 = (resized & basin_buf).astype(np.uint8)

        res_50 = model.predict(im_640, conf=0.50, verbose=False)[0]
        n_det_50 = len(res_50.masks.data) if res_50.masks is not None else 0

        inter = int(np.logical_and(ref_mask, pred_mask_25 > 0).sum())
        union = int(np.logical_or(ref_mask, pred_mask_25 > 0).sum())
        iou = float(inter / union) if union > 0 else 0.0

        all_y_ref.append(ref_mask.astype(np.uint8).ravel())
        all_y_yolo_25.append(pred_mask_25.ravel())

        per_year_results.append({
            "year": yr,
            "detections_conf_025": n_det_25,
            "detections_conf_050": n_det_50,
            "max_confidence": round(max_conf, 4),
            "yolo_area_m2": int(pred_mask_25.sum() * 100),
            "awei_ref_area_m2": int(ref_mask.sum() * 100),
            "iou_vs_awei": round(iou, 4),
        })

    agg_metrics = evaluate_predictions_dict(
        np.concatenate(all_y_ref),
        {"YOLOv8s-Seg (conf=0.25, Moti Jheel RGB)": np.concatenate(all_y_yolo_25)},
    ).to_dict(orient="records")[0]

    return {
        "model_file": str(model_path),
        "architecture": "YOLOv8s-Seg",
        "classes": model.names,
        "training_origin": {
            "dataset_yaml_in_checkpoint": ckpt_args.get("data"),
            "epochs": ckpt_args.get("epochs"),
            "imgsz": ckpt_args.get("imgsz"),
            "batch": ckpt_args.get("batch"),
            "checkpoint_date": ckpt.get("date"),
        },
        "checkpoint_val_metrics": {k: round(float(v), 5) for k, v in ckpt_metrics.items()},
        "moti_jheel_real_rgb_evaluation": {
            "aggregate_metrics_vs_awei": agg_metrics,
            "per_year": per_year_results,
        },
    }


def main() -> None:
    cfg = load_config("config.yaml")
    if not NPZ_PATH.is_file():
        raise FileNotFoundError(f"Cached composites not found at {NPZ_PATH}.")

    print("=" * 74)
    print("  JalDrishti — Real-Data ML & CV Evaluation (Non-Circular)")
    print("=" * 74)

    npz_data = np.load(NPZ_PATH, allow_pickle=False)
    rf_out = evaluate_random_forest(npz_data, cfg)
    print("\n  [1/2] Multi-Spectral Random Forest (6 Raw Bands, Holdout 2022–2026):")
    for row in rf_out["benchmark_table"]:
        print(
            f"     • {row['Method / Model']:<38} Acc={row['Overall Accuracy (%)']}% | "
            f"Prec={row['Precision (Water)']} | Rec={row['Recall (Water)']} | "
            f"F1={row['F1-Score']} | IoU={row['IoU (Water Class)']} | Kappa={row['Cohen Kappa']}"
        )

    yolo_out = evaluate_yolo_on_moti_jheel(npz_data, cfg)
    print("\n  [2/2] YOLOv8s-Seg Real Moti Jheel RGB Evaluation:")
    agg = yolo_out.get("moti_jheel_real_rgb_evaluation", {}).get("aggregate_metrics_vs_awei", {})
    print(f"     • Aggregate vs AWEI_sh (conf=0.25): {agg}")

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump({
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "random_forest_evaluation": rf_out,
            "yolo_evaluation": yolo_out,
        }, f, indent=2)

    print(f"\n  ✓ Saved ML evaluation report: {OUT_JSON}")
    print("=" * 74)


if __name__ == "__main__":
    main()

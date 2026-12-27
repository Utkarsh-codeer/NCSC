"""
Multi-Model Benchmarking and Comparison Module.
Evaluates spectral indices (NDWI, MNDWI, AWEI_sh), Multi-Spectral Random Forest,
and YOLOv8s-Seg against reference water masks with Accuracy, Precision, Recall,
F1-Score, IoU, and Cohen's Kappa.
"""

from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    cohen_kappa_score,
    f1_score,
    precision_score,
    recall_score,
)


def evaluate_predictions_dict(
    y_true: np.ndarray,
    predictions: Dict[str, np.ndarray],
) -> pd.DataFrame:
    """Evaluate any mapping of model_name -> 1D/2D binary mask against y_true."""
    y_t = np.asarray(y_true).ravel().astype(np.uint8)
    records = []
    for name, pred in predictions.items():
        p = np.asarray(pred).ravel().astype(np.uint8)
        acc = accuracy_score(y_t, p)
        prec = precision_score(y_t, p, zero_division=0)
        rec = recall_score(y_t, p, zero_division=0)
        f1 = f1_score(y_t, p, zero_division=0)
        kappa = cohen_kappa_score(y_t, p)

        intersection = np.logical_and(y_t == 1, p == 1).sum()
        union = np.logical_or(y_t == 1, p == 1).sum()
        iou = float(intersection / union) if union > 0 else 0.0

        records.append({
            "Method / Model": name,
            "Overall Accuracy (%)": round(acc * 100.0, 2),
            "Precision (Water)": round(float(prec), 4),
            "Recall (Water)": round(float(rec), 4),
            "F1-Score": round(float(f1), 4),
            "IoU (Water Class)": round(iou, 4),
            "Cohen Kappa": round(float(kappa), 4),
        })
    return pd.DataFrame(records)


def benchmark_water_extraction_models(
    y_true: np.ndarray,
    ndwi_pred: np.ndarray,
    rf_pred: np.ndarray,
    yolo_pred: Optional[np.ndarray] = None,
) -> pd.DataFrame:
    """Backwards-compatible benchmark entry point."""
    preds: Dict[str, np.ndarray] = {
        "NDWI Threshold Baseline (NDWI > 0.0)": ndwi_pred,
        "Multi-Spectral Random Forest": rf_pred,
    }
    if yolo_pred is not None:
        preds["YOLOv8s-Seg Delineator"] = yolo_pred
    return evaluate_predictions_dict(y_true, preds)

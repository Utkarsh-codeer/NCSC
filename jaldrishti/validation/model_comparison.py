"""
Multi-Model Benchmarking and Comparison Module.
Performs an empirical, head-to-head evaluation of:
1. Physical NDWI Threshold Baseline (McFeeters, 1996)
2. Supervised Multi-Spectral Random Forest (Breiman, 2001)
3. High-Resolution Instance Segmentation (YOLOv8-Seg)
"""

from typing import Any, Dict, List
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score


def benchmark_water_extraction_models(
    y_true: np.ndarray,
    ndwi_pred: np.ndarray,
    rf_pred: np.ndarray,
    yolo_pred: np.ndarray = None,
) -> pd.DataFrame:
    """
    Generate a standardized model comparison table evaluating accuracy, precision, recall, and F1.

    Parameters:
        y_true: Ground truth binary labels (1=Water, 0=Non-Water).
        ndwi_pred: Binary predictions from NDWI thresholding.
        rf_pred: Binary predictions from Multi-Spectral Random Forest.
        yolo_pred: Optional binary predictions from YOLO segmentation.

    Returns:
        pd.DataFrame: Comparative metrics table.
    """
    records = []

    models = [
        ("NDWI Threshold Baseline (NDWI > 0.0)", ndwi_pred),
        ("Multi-Spectral Random Forest (8 Bands)", rf_pred),
    ]
    if yolo_pred is not None:
        models.append(("YOLOv8-Seg High-Res Delineator", yolo_pred))

    for name, pred in models:
        acc = accuracy_score(y_true, pred)
        prec = precision_score(y_true, pred, zero_division=0)
        rec = recall_score(y_true, pred, zero_division=0)
        f1 = f1_score(y_true, pred, zero_division=0)

        # Intersection over Union (IoU) for water class (1)
        intersection = np.logical_and(y_true == 1, pred == 1).sum()
        union = np.logical_or(y_true == 1, pred == 1).sum()
        iou = float(intersection / union) if union > 0 else 0.0

        records.append({
            "Method / Model": name,
            "Overall Accuracy (%)": round(acc * 100.0, 2),
            "Precision (Water)": round(prec, 3),
            "Recall (Water)": round(rec, 3),
            "F1-Score": round(f1, 3),
            "IoU (Water Class)": round(iou, 3),
        })

    return pd.DataFrame(records)

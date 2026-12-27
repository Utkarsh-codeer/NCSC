"""
Supervised Multi-Spectral Random Forest Classifier.
Trains an ensemble of decision trees on Sentinel-2 multi-spectral features
and derived spectral indices for water boundary delineation, with support for
cross-year / spatially independent evaluation and Cohen's Kappa reporting.
"""

from typing import Any, Dict, List, Optional, Tuple
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    cohen_kappa_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split


class MultiSpectralRandomForest:
    def __init__(
        self,
        n_estimators: int = 100,
        min_samples_split: int = 5,
        random_state: int = 42,
        feature_names: Optional[List[str]] = None,
    ):
        self.n_estimators = n_estimators
        self.min_samples_split = min_samples_split
        self.random_state = random_state
        self.feature_names = feature_names or [
            "B02", "B03", "B04", "B08", "B11", "B12", "NDWI", "MNDWI", "AWEI_sh", "NDVI", "NDBI"
        ]
        self.model = RandomForestClassifier(
            n_estimators=self.n_estimators,
            min_samples_split=self.min_samples_split,
            random_state=self.random_state,
            n_jobs=-1,
        )
        self.is_trained = False
        self.validation_metrics: Dict[str, Any] = {}

    def _compute_metrics(self, y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, Any]:
        acc = float(accuracy_score(y_true, y_pred))
        prec = float(precision_score(y_true, y_pred, zero_division=0))
        rec = float(recall_score(y_true, y_pred, zero_division=0))
        f1 = float(f1_score(y_true, y_pred, zero_division=0))
        kappa = float(cohen_kappa_score(y_true, y_pred))
        cm = confusion_matrix(y_true, y_pred).tolist()
        inter = np.logical_and(y_true == 1, y_pred == 1).sum()
        union = np.logical_or(y_true == 1, y_pred == 1).sum()
        iou = float(inter / union) if union > 0 else 0.0
        importances = dict(zip(self.feature_names, [round(float(v), 5) for v in self.model.feature_importances_]))
        return {
            "accuracy": acc,
            "precision": prec,
            "recall": rec,
            "f1_score": f1,
            "cohen_kappa": kappa,
            "iou": iou,
            "confusion_matrix": cm,
            "feature_importances": importances,
        }

    def fit(
        self,
        X: np.ndarray,
        y: np.ndarray,
        test_size: float = 0.30,
    ) -> Dict[str, Any]:
        """Train with stratified random train/test split."""
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=self.random_state, stratify=y
        )
        return self.fit_with_explicit_split(X_train, y_train, X_test, y_test)

    def fit_with_explicit_split(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_test: np.ndarray,
        y_test: np.ndarray,
    ) -> Dict[str, Any]:
        """Train on explicit training split and evaluate on temporally/spatially held-out test split."""
        self.model.fit(X_train, y_train)
        self.is_trained = True
        y_pred = self.model.predict(X_test)
        self.validation_metrics = self._compute_metrics(y_test, y_pred)
        return self.validation_metrics

    def predict_raster(
        self,
        raster_features: np.ndarray,
        pixel_area_m2: float = 100.0,
        valid_mask: Optional[np.ndarray] = None,
    ) -> Tuple[np.ndarray, Dict[str, float]]:
        """
        Apply trained classifier to a 3D raster stack (H, W, N_features).
        Handles NaNs safely and supports optional AOI polygon clipping via valid_mask.
        """
        if not self.is_trained:
            raise RuntimeError("Model must be trained before calling predict_raster()")

        h, w, n_feats = raster_features.shape
        flat_features = raster_features.reshape(-1, n_feats)
        finite_rows = np.all(np.isfinite(flat_features), axis=1)

        flat_pred = np.zeros(flat_features.shape[0], dtype=np.uint8)
        if np.any(finite_rows):
            flat_pred[finite_rows] = self.model.predict(flat_features[finite_rows]).astype(np.uint8)

        pred_mask = flat_pred.reshape(h, w)
        if valid_mask is not None:
            pred_mask = pred_mask & valid_mask.astype(np.uint8)

        water_pixels = int(np.sum(pred_mask == 1))
        area_m2 = float(water_pixels * pixel_area_m2)
        area_ha = float(area_m2 / 10000.0)

        return pred_mask, {
            "water_pixel_count": water_pixels,
            "water_area_m2": area_m2,
            "water_area_ha": area_ha,
        }

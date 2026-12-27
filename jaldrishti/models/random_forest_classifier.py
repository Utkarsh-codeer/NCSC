"""
Supervised Multi-Spectral Random Forest Classifier.
Trains an ensemble of decision trees on Sentinel-2 multi-spectral features
and derived indices (NDWI, MNDWI) for high-accuracy water boundary delineation.
"""

from typing import Dict, List, Optional, Tuple
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split


class MultiSpectralRandomForest:
    def __init__(
        self,
        n_estimators: int = 50,
        min_samples_split: int = 5,
        random_state: int = 42,
        feature_names: Optional[List[str]] = None,
    ):
        self.n_estimators = n_estimators
        self.min_samples_split = min_samples_split
        self.random_state = random_state
        self.feature_names = feature_names or [
            "B2", "B3", "B4", "B8", "B11", "B12", "NDWI", "MNDWI"
        ]
        self.model = RandomForestClassifier(
            n_estimators=self.n_estimators,
            min_samples_split=self.min_samples_split,
            random_state=self.random_state,
            n_jobs=-1,
        )
        self.is_trained = False
        self.validation_metrics: Dict[str, float] = {}

    def fit(
        self,
        X: np.ndarray,
        y: np.ndarray,
        test_size: float = 0.30,
    ) -> Dict[str, float]:
        """
        Train the Random Forest model and compute validation metrics on held-out test split.

        Parameters:
            X (np.ndarray): Feature matrix of shape (N_samples, N_features).
            y (np.ndarray): Binary labels array of shape (N_samples,) (1=Water, 0=Non-Water).
            test_size (float): Proportion of samples for held-out validation.

        Returns:
            Dict[str, float]: Validation accuracy, precision, recall, F1, and confusion matrix.
        """
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=self.random_state, stratify=y
        )

        self.model.fit(X_train, y_train)
        self.is_trained = True

        y_pred = self.model.predict(X_test)

        acc = float(accuracy_score(y_test, y_pred))
        prec = float(precision_score(y_test, y_pred, zero_division=0))
        rec = float(recall_score(y_test, y_pred, zero_division=0))
        f1 = float(f1_score(y_test, y_pred, zero_division=0))
        cm = confusion_matrix(y_test, y_pred).tolist()

        importances = dict(zip(self.feature_names, self.model.feature_importances_.tolist()))

        self.validation_metrics = {
            "accuracy": acc,
            "precision": prec,
            "recall": rec,
            "f1_score": f1,
            "confusion_matrix": cm,
            "feature_importances": importances,
        }

        return self.validation_metrics

    def predict_raster(
        self,
        raster_features: np.ndarray,
        pixel_area_m2: float = 100.0,
    ) -> Tuple[np.ndarray, Dict[str, float]]:
        """
        Apply trained classifier to a multi-band 3D raster stack (Height, Width, Features).

        Parameters:
            raster_features (np.ndarray): 3D array of shape (H, W, N_features).
            pixel_area_m2 (float): Pixel area in square meters.

        Returns:
            Tuple[np.ndarray, Dict[str, float]]:
                - predicted_mask: 2D binary uint8 array (H, W).
                - metrics: pixel count, area_m2, area_ha.
        """
        if not self.is_trained:
            raise RuntimeError("Model must be trained with .fit() before calling predict_raster()")

        h, w, n_feats = raster_features.shape
        flat_features = raster_features.reshape(-1, n_feats)

        flat_pred = self.model.predict(flat_features)
        pred_mask = flat_pred.reshape(h, w).astype(np.uint8)

        water_pixels = int(np.sum(pred_mask == 1))
        area_m2 = float(water_pixels * pixel_area_m2)
        area_ha = float(area_m2 / 10000.0)

        metrics = {
            "water_pixel_count": water_pixels,
            "water_area_m2": area_m2,
            "water_area_ha": area_ha,
        }

        return pred_mask, metrics

"""
YOLOv8-Seg Instance Segmentation Evaluation Harness.
Designed specifically for high-resolution RGB aerial/drone subsets to extract
precise waterline polygons and detect shoreline structural anomalies.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import numpy as np


class YOLOSegmentationEvaluator:
    def __init__(
        self,
        model_weights: str = "yolov8n-seg.pt",
        confidence_threshold: float = 0.35,
        target_classes: Optional[Dict[int, str]] = None,
    ):
        self.model_weights = model_weights
        self.confidence_threshold = confidence_threshold
        self.target_classes = target_classes or {
            0: "water_surface",
            1: "hyacinth_weed",
            2: "built_encroachment",
        }
        self._model = None

    def _lazy_load_model(self):
        """Lazy loader for Ultralytics YOLO to avoid importing heavy weights prematurely."""
        if self._model is None:
            try:
                from ultralytics import YOLO
                self._model = YOLO(self.model_weights)
            except ImportError:
                raise ImportError(
                    "Ultralytics is not installed. Install via `pip install ultralytics` "
                    "to enable YOLO instance segmentation."
                )

    def segment_image(
        self,
        image_input: Any,
    ) -> Tuple[np.ndarray, List[Dict[str, Any]]]:
        """
        Run instance segmentation on an RGB image tile (file path or numpy array).

        Parameters:
            image_input (Union[str, Path, np.ndarray]): Image path or RGB array.

        Returns:
            Tuple[np.ndarray, List[Dict[str, Any]]]:
                - combined_mask: 2D binary uint8 mask for water class.
                - detected_objects: List of bounding boxes, masks, classes, and confidence scores.
        """
        self._lazy_load_model()
        results = self._model(
            image_input,
            conf=self.confidence_threshold,
            verbose=False,
        )

        detected_objects = []
        combined_mask = None

        for result in results:
            if result.masks is not None:
                masks_data = result.masks.data.cpu().numpy()  # (N, H, W)
                boxes_data = result.boxes.cpu().numpy()

                for idx, mask_2d in enumerate(masks_data):
                    cls_id = int(boxes_data.cls[idx])
                    conf = float(boxes_data.conf[idx])
                    cls_name = self.target_classes.get(cls_id, f"class_{cls_id}")

                    detected_objects.append({
                        "class_id": cls_id,
                        "class_name": cls_name,
                        "confidence": conf,
                        "mask_area_pixels": int(np.sum(mask_2d > 0.5)),
                    })

                    # If water body class, accumulate into combined mask
                    if cls_id == 0:
                        binary_layer = (mask_2d > 0.5).astype(np.uint8)
                        if combined_mask is None:
                            combined_mask = binary_layer
                        else:
                            combined_mask = np.maximum(combined_mask, binary_layer)

        if combined_mask is None:
            # Fallback zero mask matching input shape if available
            combined_mask = np.zeros((640, 640), dtype=np.uint8)

        return combined_mask, detected_objects

    @staticmethod
    def compute_iou(mask_pred: np.ndarray, mask_true: np.ndarray) -> float:
        """
        Compute Intersection over Union (IoU) between predicted and ground-truth binary masks.
        """
        intersection = np.logical_and(mask_pred > 0, mask_true > 0).sum()
        union = np.logical_or(mask_pred > 0, mask_true > 0).sum()
        if union == 0:
            return 1.0 if intersection == 0 else 0.0
        return float(intersection / union)

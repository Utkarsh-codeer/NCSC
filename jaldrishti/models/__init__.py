"""
Machine Learning and Classification Models for Water Extraction.
Includes:
- NDWI Threshold Baseline
- Supervised Multi-Spectral Random Forest Classifier
- YOLOv8-Seg High-Resolution Evaluation Harness
"""

from .ndwi_baseline import extract_water_ndwi_baseline
from .random_forest_classifier import MultiSpectralRandomForest
from .yolo_segmentation_eval import YOLOSegmentationEvaluator

__all__ = [
    "extract_water_ndwi_baseline",
    "MultiSpectralRandomForest",
    "YOLOSegmentationEvaluator",
]

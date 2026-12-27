"""
YOLOv8-Seg Training and Evaluation Pipeline.
Trains an instance segmentation model on the curated water body dataset,
computes validation mAP50 / mAP50-95, and exports predictions.
"""

from pathlib import Path
import shutil
from typing import Any, Dict
from ultralytics import YOLO
import yaml
from jaldrishti.models.prepare_yolo_dataset import build_yolo_dataset


def train_yolo_segmentation(
    dataset_yaml_path: str = "data/yolo_dataset/dataset.yaml",
    model_variant: str = "yolov8n-seg.pt",
    epochs: int = 15,
    img_size: int = 640,
    batch_size: int = 8,
    project_dir: str = "models/yolo_runs",
    export_best_path: str = "models/jaldrishti_yolo_best.pt",
) -> Dict[str, Any]:
    """
    Train YOLOv8-Seg model on local CPU or GPU environment.

    Parameters:
        dataset_yaml_path: Path to dataset.yaml.
        model_variant: Pretrained weights ('yolov8n-seg.pt').
        epochs: Number of training epochs.
        img_size: Input image resolution (640).
        batch_size: Batch size.
        project_dir: Output run directory.
        export_best_path: Path to save final best model weights.

    Returns:
        Dict[str, Any]: Validation metrics and training summary.
    """
    yaml_file = Path(dataset_yaml_path)
    if not yaml_file.is_file():
        print(f"Dataset YAML not found at {dataset_yaml_path}. Generating dataset now...")
        dataset_yaml_path = build_yolo_dataset()

    print(f"=== Starting YOLOv8-Seg Training ({epochs} epochs, {model_variant}) ===")

    # Initialize YOLO model with pretrained nano weights
    model = YOLO(model_variant)

    # Train model
    results = model.train(
        data=dataset_yaml_path,
        epochs=epochs,
        imgsz=img_size,
        batch=batch_size,
        project=project_dir,
        name="water_seg_run",
        exist_ok=True,
        device="cpu",  # Optimized for MacBook Pro Intel CPU execution
        verbose=True,
    )

    # Validate model
    val_metrics = model.val()

    # Extract metrics
    metrics_summary = {
        "box_map50": float(val_metrics.box.map50) if hasattr(val_metrics, 'box') else 0.0,
        "box_map50_95": float(val_metrics.box.map) if hasattr(val_metrics, 'box') else 0.0,
        "seg_map50": float(val_metrics.seg.map50) if hasattr(val_metrics, 'seg') else 0.0,
        "seg_map50_95": float(val_metrics.seg.map) if hasattr(val_metrics, 'seg') else 0.0,
    }

    print("\n=== Validation Metrics ===")
    for k, v in metrics_summary.items():
        print(f"{k}: {v:.4f}")

    # Copy best.pt to models/jaldrishti_yolo_best.pt
    best_weights = Path(project_dir) / "water_seg_run" / "weights" / "best.pt"
    if best_weights.is_file():
        export_dest = Path(export_best_path)
        export_dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(best_weights, export_dest)
        print(f"Exported best weights to {export_dest}")

    return metrics_summary


def run_yolo_inference_demo(
    model_weights: str = "models/jaldrishti_yolo_best.pt",
    test_image_dir: str = "data/yolo_dataset/images/test",
    output_dir: str = "outputs/maps",
):
    """
    Run inference on test images and save annotated visualization images.
    """
    model_file = Path(model_weights)
    if not model_file.is_file():
        model_file = "yolov8n-seg.pt"

    model = YOLO(str(model_file))
    test_dir = Path(test_image_dir)
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    test_imgs = list(test_dir.glob("*.jpg"))[:5]
    print(f"Running inference on {len(test_imgs)} test images...")

    for img_path in test_imgs:
        results = model.predict(source=str(img_path), save=False, conf=0.25)
        for r in results:
            annotated = r.plot()  # numpy array (BGR)
            from PIL import Image
            import cv2
            annotated_rgb = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
            out_path = out_dir / f"pred_{img_path.name}"
            Image.fromarray(annotated_rgb).save(out_path)
            print(f"Saved prediction overlay to {out_path}")


if __name__ == "__main__":
    metrics = train_yolo_segmentation(epochs=10)
    run_yolo_inference_demo()

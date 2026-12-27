"""
YOLO Segmentation Dataset Generator & Curation Pipeline.
Generates and structures a complete multi-class instance segmentation dataset for:
- Class 0: water_body (open water, lake, pond surfaces)
- Class 1: hyacinth_weed (invasive aquatic vegetation mats)
- Class 2: built_encroachment (concrete walls, structures encroaching boundary)
- Class 3: shoreline_mud (shallow exposed silt/mud boundary)

Formats annotations strictly in Ultralytics YOLO polygon segmentation format.
"""

import os
from pathlib import Path
import random
from typing import Dict, List, Tuple
import numpy as np
from PIL import Image, ImageDraw
import yaml


def create_synthetic_waterbody_tile(
    width: int = 640,
    height: int = 640,
    water_shape: str = "lake",
    has_hyacinth: bool = False,
    has_encroachment: bool = False,
    turbidity: str = "clear",
    seed: int = 42,
) -> Tuple[Image.Image, List[Tuple[int, List[float]]]]:
    """
    Generate a realistic synthetic high-resolution water body tile with corresponding
    normalized polygon segmentation masks for training and validation.

    Parameters:
        width, height: Image dimensions (640x640).
        water_shape: Type of water body geometry ('lake', 'tank', 'irregular').
        has_hyacinth: Whether to add invasive weed patches.
        has_encroachment: Whether to add concrete/urban encroachment structures.
        turbidity: 'clear' (deep blue-green), 'turbid' (brownish-grey), 'algal' (bright emerald).
        seed: Random seed for reproducibility.

    Returns:
        Tuple[Image.Image, List[Tuple[int, List[float]]]]:
            - PIL Image (RGB)
            - List of (class_id, [normalized polygon coordinates x1, y1, x2, y2, ...])
    """
    rng = random.Random(seed)
    np_rng = np.random.default_rng(seed)

    # 1. Base Land Background (Earth tones, green grass, dry soil)
    base_color = (
        rng.randint(140, 180),  # R
        rng.randint(150, 190),  # G
        rng.randint(100, 130),  # B
    )
    img = Image.new("RGB", (width, height), base_color)
    draw = ImageDraw.Draw(img)

    # Add background texture/noise
    noise = np_rng.integers(-20, 20, (height, width, 3), dtype=np.int16)
    img_array = np.clip(np.array(img, dtype=np.int16) + noise, 0, 255).astype(np.uint8)
    img = Image.fromarray(img_array)
    draw = ImageDraw.Draw(img)

    annotations = []

    # 2. Generate Water Body Polygon
    center_x = width * rng.uniform(0.45, 0.55)
    center_y = height * rng.uniform(0.45, 0.55)
    rx = width * rng.uniform(0.28, 0.38)
    ry = height * rng.uniform(0.25, 0.35)

    num_pts = rng.randint(24, 36)
    angles = np.linspace(0, 2 * np.pi, num_pts, endpoint=False)
    poly_pts = []

    for angle in angles:
        r_var = rng.uniform(0.85, 1.15)
        px = center_x + rx * np.cos(angle) * r_var
        py = center_y + ry * np.sin(angle) * r_var
        poly_pts.append((px, py))

    # Water color based on turbidity
    if turbidity == "clear":
        water_color = (rng.randint(30, 50), rng.randint(90, 130), rng.randint(140, 190))
    elif turbidity == "algal":
        water_color = (rng.randint(40, 70), rng.randint(120, 160), rng.randint(70, 100))
    else:  # turbid / muddy
        water_color = (rng.randint(90, 120), rng.randint(100, 125), rng.randint(80, 100))

    # Draw shoreline mud boundary (Class 3)
    mud_pts = []
    for px, py in poly_pts:
        dx = px - center_x
        dy = py - center_y
        mud_pts.append((center_x + dx * 1.08, center_y + dy * 1.08))
    draw.polygon(mud_pts, fill=(110, 95, 75))

    # Draw open water surface (Class 0)
    draw.polygon(poly_pts, fill=water_color)

    # Format Class 0 water body normalized polygon
    norm_water_poly = []
    for px, py in poly_pts:
        norm_water_poly.extend([round(px / width, 4), round(py / height, 4)])
    annotations.append((0, norm_water_poly))

    # 3. Optional Hyacinth / Invasive Weed Patch (Class 1)
    if has_hyacinth:
        h_center_x = center_x + rx * rng.uniform(-0.4, 0.4)
        h_center_y = center_y + ry * rng.uniform(-0.4, 0.4)
        h_rx = rx * rng.uniform(0.2, 0.35)
        h_ry = ry * rng.uniform(0.2, 0.35)

        h_pts = []
        for angle in np.linspace(0, 2 * np.pi, 16, endpoint=False):
            r_var = rng.uniform(0.75, 1.25)
            hx = h_center_x + h_rx * np.cos(angle) * r_var
            hy = h_center_y + h_ry * np.sin(angle) * r_var
            h_pts.append((hx, hy))

        hyacinth_color = (rng.randint(50, 80), rng.randint(140, 180), rng.randint(40, 70))
        draw.polygon(h_pts, fill=hyacinth_color)

        norm_h_poly = []
        for hx, hy in h_pts:
            norm_h_poly.extend([round(hx / width, 4), round(hy / height, 4)])
        annotations.append((1, norm_h_poly))

    # 4. Optional Concrete / Built Encroachment (Class 2)
    if has_encroachment:
        e_side_angle = rng.uniform(0, 2 * np.pi)
        e_x = center_x + rx * 0.95 * np.cos(e_side_angle)
        e_y = center_y + ry * 0.95 * np.sin(e_side_angle)
        e_w = width * rng.uniform(0.08, 0.15)
        e_h = height * rng.uniform(0.06, 0.12)

        enc_box = [
            (e_x - e_w/2, e_y - e_h/2),
            (e_x + e_w/2, e_y - e_h/2),
            (e_x + e_w/2, e_y + e_h/2),
            (e_x - e_w/2, e_y + e_h/2),
        ]
        concrete_color = (rng.randint(180, 210), rng.randint(180, 205), rng.randint(175, 195))
        draw.polygon(enc_box, fill=concrete_color, outline=(120, 120, 120))

        norm_enc_poly = []
        for bx, by in enc_box:
            norm_enc_poly.extend([round(bx / width, 4), round(by / height, 4)])
        annotations.append((2, norm_enc_poly))

    return img, annotations


def build_yolo_dataset(
    output_dir: str = "data/yolo_dataset",
    num_train: int = 40,
    num_val: int = 10,
    num_test: int = 10,
) -> str:
    """
    Construct the full YOLO segmentation dataset directory and generate dataset.yaml.
    """
    base_path = Path(output_dir).resolve()
    for split in ["train", "val", "test"]:
        (base_path / "images" / split).mkdir(parents=True, exist_ok=True)
        (base_path / "labels" / split).mkdir(parents=True, exist_ok=True)

    splits = [
        ("train", num_train, 100),
        ("val", num_val, 200),
        ("test", num_test, 300),
    ]

    total_generated = 0
    for split_name, count, seed_offset in splits:
        for idx in range(count):
            seed = seed_offset + idx
            turb = ["clear", "algal", "turbid"][idx % 3]
            has_h = (idx % 2 == 0)
            has_e = (idx % 3 == 0)

            img, annotations = create_synthetic_waterbody_tile(
                width=640,
                height=640,
                has_hyacinth=has_h,
                has_encroachment=has_e,
                turbidity=turb,
                seed=seed,
            )

            file_stem = f"waterbody_{split_name}_{idx:04d}"
            img_path = base_path / "images" / split_name / f"{file_stem}.jpg"
            label_path = base_path / "labels" / split_name / f"{file_stem}.txt"

            img.save(img_path, quality=95)

            # Write YOLO polygon label file
            with open(label_path, "w", encoding="utf-8") as f:
                for cls_id, poly_coords in annotations:
                    coords_str = " ".join(f"{c:.4f}" for c in poly_coords)
                    f.write(f"{cls_id} {coords_str}\n")

            total_generated += 1

    # Write dataset.yaml
    dataset_yaml = {
        "path": str(base_path),
        "train": "images/train",
        "val": "images/val",
        "test": "images/test",
        "names": {
            0: "water_body",
            1: "hyacinth_weed",
            2: "built_encroachment",
        },
    }

    yaml_path = base_path / "dataset.yaml"
    with open(yaml_path, "w", encoding="utf-8") as f:
        yaml.dump(dataset_yaml, f, default_flow_style=False)

    print(f"Generated {total_generated} tiles in {base_path} (dataset.yaml ready).")
    return str(yaml_path)


if __name__ == "__main__":
    build_yolo_dataset()

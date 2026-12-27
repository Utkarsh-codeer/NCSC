"""
Downloader and YOLO Polygon Formatter for GitHub Sentinel-2 Water Segmentation Dataset.
Source Repository: https://github.com/radekszostak/sentinel-river-segmentation-dataset
Downloads real Sentinel-2 satellite RGB tiles and binary water masks, converts mask
contours to normalized YOLO segmentation polygons, and organizes train/val/test splits.
"""

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
from typing import List
import urllib.request
import numpy as np
from PIL import Image
import yaml

GITHUB_RAW_BASE = "https://raw.githubusercontent.com/radekszostak/sentinel-river-segmentation-dataset/main"


def download_file(url: str, dest_path: Path) -> bool:
    try:
        urllib.request.urlretrieve(url, dest_path)
        return True
    except Exception as e:
        print(f"Failed to download {url}: {e}")
        return False


def mask_to_yolo_polygons(mask_path: Path, min_area_px: int = 50) -> List[List[float]]:
    """
    Convert a binary mask PNG into normalized YOLO polygon coordinates.
    Uses OpenCV if available, with a robust pure NumPy / PIL contour boundary fallback.
    """
    try:
        import cv2
        mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
        if mask is None:
            return []
        h, w = mask.shape
        _, binary = cv2.threshold(mask, 127, 255, cv2.THRESH_BINARY)
        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        polygons = []

        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < min_area_px:
                continue

            epsilon = 0.005 * cv2.arcLength(cnt, True)
            approx = cv2.approxPolyDP(cnt, epsilon, True)

            if len(approx) < 3:
                continue

            poly_norm = []
            for pt in approx.reshape(-1, 2):
                norm_x = round(float(pt[0]) / w, 4)
                norm_y = round(float(pt[1]) / h, 4)
                poly_norm.extend([norm_x, norm_y])

            polygons.append(poly_norm)
        return polygons
    except ImportError:
        # Fallback pure PIL / NumPy bounding polygon
        im = Image.open(mask_path).convert("L")
        arr = np.array(im) > 127
        h, w = arr.shape
        if not np.any(arr):
            return []

        # Extract bounding box points as coarse polygon if OpenCV unavailable
        rows = np.any(arr, axis=1)
        cols = np.any(arr, axis=0)
        rmin, rmax = np.where(rows)[0][[0, -1]]
        cmin, cmax = np.where(cols)[0][[0, -1]]

        poly_norm = [
            round(float(cmin) / w, 4), round(float(rmin) / h, 4),
            round(float(cmax) / w, 4), round(float(rmin) / h, 4),
            round(float(cmax) / w, 4), round(float(rmax) / h, 4),
            round(float(cmin) / w, 4), round(float(rmax) / h, 4),
        ]
        return [poly_norm]


def fetch_and_build_github_water_dataset(
    output_dir: str = "data/yolo_dataset",
    num_train: int = 40,
    num_val: int = 10,
    num_test: int = 10,
) -> str:
    """
    Download real Sentinel-2 satellite water images and masks from GitHub
    and format into Ultralytics YOLO segmentation dataset.
    """
    base_path = Path(output_dir).resolve()
    for split in ["train", "val", "test"]:
        (base_path / "images" / split).mkdir(parents=True, exist_ok=True)
        (base_path / "labels" / split).mkdir(parents=True, exist_ok=True)

    temp_raw = base_path / "raw_downloads"
    temp_raw.mkdir(parents=True, exist_ok=True)

    total_images_needed = num_train + num_val + num_test

    sample_ids = [
        1, 10, 100, 1002, 1003, 1004, 1005, 1006, 1007, 1008, 1009, 101,
        1010, 1011, 1012, 1013, 1014, 1015, 1016, 1017, 1018, 1019, 102,
        1020, 1021, 1022, 1023, 1024, 1025, 1026, 1027, 1028, 1029, 103,
        1030, 1031, 1032, 1033, 1034, 1035, 1036, 1037, 1038, 1039, 104,
        1040, 1041, 1042, 1043, 1044, 1045, 1046, 1047, 1048, 1049, 105,
        1050, 1051, 1052, 1053, 1054, 1055, 1056, 1057, 1058, 1059, 106,
        1060, 1061, 1062, 1063, 1064, 1065, 1066, 1067, 1068, 1069, 107
    ][:total_images_needed]

    print(f"Downloading {len(sample_ids)} real Sentinel-2 satellite scenes from GitHub repository...")

    download_tasks = []
    for img_id in sample_ids:
        img_url = f"{GITHUB_RAW_BASE}/x_train/{img_id}.jpg"
        mask_url = f"{GITHUB_RAW_BASE}/y_train/{img_id}.png"
        img_dest = temp_raw / f"{img_id}.jpg"
        mask_dest = temp_raw / f"{img_id}.png"
        download_tasks.append((img_url, img_dest))
        download_tasks.append((mask_url, mask_dest))

    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(download_file, url, dest) for url, dest in download_tasks]
        for f in futures:
            f.result()

    print("Download complete. Converting masks to YOLO polygon annotations...")

    train_ids = sample_ids[:num_train]
    val_ids = sample_ids[num_train:num_train + num_val]
    test_ids = sample_ids[num_train + num_val:num_train + num_val + num_test]

    splits_map = [
        ("train", train_ids),
        ("val", val_ids),
        ("test", test_ids),
    ]

    valid_count = 0
    for split_name, ids_list in splits_map:
        for img_id in ids_list:
            img_src = temp_raw / f"{img_id}.jpg"
            mask_src = temp_raw / f"{img_id}.png"

            if not img_src.is_file() or not mask_src.is_file():
                continue

            polygons = mask_to_yolo_polygons(mask_src)

            target_img = base_path / "images" / split_name / f"sentinel2_water_{img_id:04d}.jpg"
            target_lbl = base_path / "labels" / split_name / f"sentinel2_water_{img_id:04d}.txt"

            im = Image.open(img_src)
            im_resized = im.resize((640, 640), Image.Resampling.BILINEAR)
            im_resized.save(target_img, quality=95)

            with open(target_lbl, "w", encoding="utf-8") as f:
                for poly in polygons:
                    poly_str = " ".join(f"{coord:.4f}" for coord in poly)
                    f.write(f"0 {poly_str}\n")

            valid_count += 1

    dataset_yaml = {
        "path": str(base_path),
        "train": "images/train",
        "val": "images/val",
        "test": "images/test",
        "names": {
            0: "water_body",
        },
    }

    yaml_path = base_path / "dataset.yaml"
    with open(yaml_path, "w", encoding="utf-8") as f:
        yaml.dump(dataset_yaml, f, default_flow_style=False)

    print(f"Successfully processed {valid_count} real Sentinel-2 satellite scenes from GitHub.")
    print(f"Dataset configuration saved to: {yaml_path}")
    return str(yaml_path)


if __name__ == "__main__":
    fetch_and_build_github_water_dataset()

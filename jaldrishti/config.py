"""
Configuration loader for JalDrishti.
Parses config.yaml and provides typed parameters across all submodules.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional
import yaml


@dataclass
class SiteConfig:
    name: str
    district: str
    state: str
    country: str
    coordinates: List[List[float]]
    latitude: float = 26.4761
    longitude: float = 80.3141
    osm_way_ids: List[int] = field(default_factory=lambda: [33099232, 33099233])
    basin_buffer_m: float = 10.0
    riparian_buffer_m: float = 250.0


@dataclass
class RemoteSensingConfig:
    start_date: str
    end_date: str
    max_cloud_percentage: int
    satellite_collection: str
    pixel_resolution_m: int
    pixel_area_m2: int
    cloud_mask_method: str
    min_clear_pixel_fraction: float = 0.90
    stac_endpoint: str = "https://planetarycomputer.microsoft.com/api/stac/v1"
    pre_monsoon_months: List[int] = field(default_factory=lambda: [3, 4, 5])
    post_monsoon_months: List[int] = field(default_factory=lambda: [10, 11, 12])


@dataclass
class SpectralIndicesConfig:
    ndwi_threshold: float
    mndwi_threshold: float
    awei_sh_threshold: float
    ndvi_threshold: float = 0.25
    ndbi_threshold: float = 0.0


@dataclass
class RandomForestConfig:
    n_estimators: int
    min_samples_split: int
    features: List[str]
    train_test_split: float
    class_labels: Dict[int, str]


@dataclass
class YOLOConfig:
    enabled_for_highres: bool
    model_variant: str
    input_size: int
    batch_size: int
    epochs: int
    confidence_threshold: float
    target_classes: Dict[int, str]


@dataclass
class StatisticsConfig:
    alpha: float
    aggregation: str
    monsoon_months: List[int]
    decoupling_r_threshold: float = 0.35


@dataclass
class GroundTruthConfig:
    acceptable_error_pct: float
    target_crs: str
    gpx_path: str = "data/ground_truth/moti_jheel_perimeter.gpx"
    geojson_path: str = "data/ground_truth/moti_jheel_osm_boundary.geojson"


@dataclass
class JalDrishtiConfig:
    project_name: str
    focal_theme: str
    version: str
    random_seed: int
    site: SiteConfig
    remote_sensing: RemoteSensingConfig
    spectral_indices: SpectralIndicesConfig
    random_forest: RandomForestConfig
    yolo: YOLOConfig
    statistics: StatisticsConfig
    ground_truth: GroundTruthConfig


def load_config(config_path: str = "config.yaml") -> JalDrishtiConfig:
    """Load and validate the YAML configuration file."""
    path = Path(config_path)
    if not path.is_file():
        root = Path(__file__).resolve().parent.parent
        path = root / config_path
        if not path.is_file():
            raise FileNotFoundError(f"Configuration file not found at {config_path}")

    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    return JalDrishtiConfig(
        project_name=data["project"]["name"],
        focal_theme=data["project"]["focal_theme"],
        version=data["project"]["version"],
        random_seed=data["project"]["random_seed"],
        site=SiteConfig(**data["site"]),
        remote_sensing=RemoteSensingConfig(**data["remote_sensing"]),
        spectral_indices=SpectralIndicesConfig(**data["spectral_indices"]),
        random_forest=RandomForestConfig(**data["machine_learning"]["random_forest"]),
        yolo=YOLOConfig(**data["machine_learning"]["yolo_segmentation"]),
        statistics=StatisticsConfig(**data["statistics"]),
        ground_truth=GroundTruthConfig(**data["ground_truth"]),
    )

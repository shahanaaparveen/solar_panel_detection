"""Environment-backed defaults for independent model roles."""
from dataclasses import dataclass
import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
MODELS_DIR = Path(os.getenv("MODEL_DIR", BACKEND_DIR / "models"))


@dataclass(frozen=True)
class ModelConfig:
    role: str
    path: Path
    task: str
    modality: str
    image_size: int = 1024
    confidence: float = 0.25
    iou: float = 0.5
    version: str = "unversioned"
    device: str = "auto"


def _config(role, env_prefix, filename, modality):
    return ModelConfig(role,
        Path(os.getenv(f"{env_prefix}_MODEL_PATH", MODELS_DIR / filename)), "detect", modality,
        int(os.getenv(f"{env_prefix}_IMAGE_SIZE", "1024")),
        float(os.getenv(f"{env_prefix}_CONFIDENCE", "0.25")),
        float(os.getenv(f"{env_prefix}_IOU", "0.5")),
        os.getenv(f"{env_prefix}_MODEL_VERSION", "unversioned"),
        os.getenv(f"{env_prefix}_MODEL_DEVICE", os.getenv("MODEL_DEVICE", "auto")))


MODEL_CONFIGS = {
    "panel_detection": _config("panel_detection", "PANEL", "panel_detection.pt", "rgb"),
    "thermal_defect_detection": _config("thermal_defect_detection", "THERMAL", "thermal_defects.pt", "thermal"),
    "rgb_defect_detection": _config("rgb_defect_detection", "RGB", "rgb_defects.pt", "rgb"),
}

# Placeholder, not from a standard; confirm with supervisor.
DEFAULT_HYBRID_SEVERITY_BANDS = (
    (8.0, "HIGH"),
    (5.0, "MEDIUM"),
    (3.0, "LOW"),
)


def get_hybrid_thermal_config() -> dict:
    """Read hybrid radiometric detector settings from env without caching test overrides."""
    # Placeholder, not from a standard; confirm with supervisor.
    low_c = float(os.getenv("HYBRID_BAND_LOW_C", "3.0"))
    med_c = float(os.getenv("HYBRID_BAND_MEDIUM_C", "5.0"))
    high_c = float(os.getenv("HYBRID_BAND_HIGH_C", "8.0"))
    bands = ((high_c, "HIGH"), (med_c, "MEDIUM"), (low_c, "LOW"))
    return {
        "enabled": os.getenv("HYBRID_THERMAL_ENABLED", "false").lower() == "true",
        "sdk_dir": os.getenv("DJI_TSDK_DIR", "").strip(),
        "use_xmp_lrf_distance": os.getenv("HYBRID_USE_XMP_LRF_DISTANCE", "true").lower() == "true",
        "grayscale_yolo_input": os.getenv("THERMAL_GRAYSCALE_YOLO_INPUT", "true").lower() == "true",
        "bg_kernel": int(os.getenv("HYBRID_BG_KERNEL", "31")),
        "delta_threshold_c": float(os.getenv("HYBRID_DELTA_THRESHOLD_C", str(low_c))),
        "unconfirmed_delta_c": float(os.getenv("HYBRID_UNCONFIRMED_DELTA_C", "5.0")),
        "min_area_raw_px": int(os.getenv("HYBRID_MIN_AREA_RAW_PX", "12")),
        "rough_thr_c": float(os.getenv("HYBRID_ROUGH_THR_C", "0.10")),
        "confirm_with_yolo": os.getenv("HYBRID_CONFIRM_YOLO", "true").lower() == "true",
        "confirm_iou": float(os.getenv("HYBRID_CONFIRM_IOU", "0.30")),
        "yolo_imgsz": int(os.getenv("HYBRID_YOLO_IMGSZ", "640")),
        "yolo_conf": float(os.getenv("HYBRID_YOLO_CONF", "0.20")),
        "severity_bands": bands,
    }


HYBRID_THERMAL_CONFIG = get_hybrid_thermal_config()

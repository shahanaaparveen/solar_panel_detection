"""Thermal defect model service."""
from ..config import get_hybrid_thermal_config
from .base_detector import infer
from .hybrid_thermal_detector import detect_thermal_hybrid, is_visible_filename


def detect_thermal(image_path, **kwargs):
    if is_visible_filename(image_path):
        return [], 0.0, "skipped_visible_frame"
    use_hybrid = kwargs.pop("hybrid", get_hybrid_thermal_config()["enabled"])
    if use_hybrid:
        return detect_thermal_hybrid(image_path, **kwargs)
    return infer("thermal_defect_detection", image_path, "thermal", **kwargs)

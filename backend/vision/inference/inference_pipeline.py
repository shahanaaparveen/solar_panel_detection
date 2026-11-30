"""Route inference to a model dedicated to its modality."""
from uuid import uuid4
from ..config import get_hybrid_thermal_config
from ..models.model_registry import ModelLoadError, ModelUnavailable, registry
from .hybrid_thermal_detector import (
    detect_thermal_hybrid_with_meta,
    is_thermal_filename,
    is_visible_filename,
)
from .thermal_detector import detect_thermal
from .rgb_detector import detect_rgb


def analyze_image(image_path, modality, **kwargs):
    if modality not in {"thermal", "rgb"}:
        return {"status": "UNSUPPORTED_MODALITY", "detections": [], "model_id": None}
    if modality == "thermal" and is_visible_filename(image_path):
        return {
            "status": "SKIPPED_NON_THERMAL",
            "message": "Visible (*_V) image skipped by thermal detector; returning 0 thermal detections.",
            "detections": [],
            "model_id": "thermal_defect_detection",
        }
    if modality == "rgb" and is_thermal_filename(image_path):
        return {
            "status": "SKIPPED_THERMAL_IN_RGB",
            "message": "Thermal (*_T) image skipped by RGB detector.",
            "detections": [],
            "model_id": "rgb_defect_detection",
        }

    role = f"{modality}_defect_detection"
    use_hybrid = modality == "thermal" and kwargs.pop("hybrid", get_hybrid_thermal_config()["enabled"])
    extra_meta = {}
    try:
        if use_hybrid:
            detections, elapsed_ms, version, extra_meta = detect_thermal_hybrid_with_meta(image_path, **kwargs)
        else:
            detector = detect_thermal if modality == "thermal" else detect_rgb
            detections, elapsed_ms, version = detector(image_path, **kwargs)
    except ModelLoadError as exc:
        return {"status": "MODEL_ERROR", "message": str(exc), "detections": [], "model_id": f"{modality}_defect_detection"}
    except ModelUnavailable as exc:
        return {"status": "MODEL_UNAVAILABLE", "message": str(exc), "detections": [], "model_id": f"{modality}_defect_detection"}

    model_run_id = uuid4().hex
    model_info = registry.describe(role)
    sha = extra_meta.get("model_sha256") or model_info.get("sha256")
    for detection in detections:
        detection["model_version"] = version
        if detection.get("model_sha256") is None:
            detection["model_sha256"] = sha
        detection["model_run_id"] = model_run_id
        detection["inference_ms"] = elapsed_ms
        if detection.get("model_conf") is None and detection.get("detection_source") != "radiometric_candidate":
            detection["model_conf"] = detection.get("confidence")
        detection.setdefault("severity_status", "UNVALIDATED")

    payload = {
        "status": extra_meta.get("status", "COMPLETED"),
        "detections": detections,
        "model_id": model_info.get("model_id", role),
        "model_role": role,
        "model_run_id": model_run_id,
        "model_version": version,
        "model_sha256": sha,
        "model_metadata": model_info,
        "inference_ms": elapsed_ms,
    }
    if extra_meta.get("message"):
        payload["message"] = extra_meta["message"]
    if extra_meta.get("radiometric_status"):
        payload["radiometric_status"] = extra_meta["radiometric_status"]
    return payload

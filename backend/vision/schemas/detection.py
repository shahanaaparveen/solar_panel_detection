"""Shared detection response builders."""
from dataclasses import dataclass, asdict
from typing import Optional


@dataclass
class Detection:
    class_id: int
    class_name: str
    confidence: float
    bbox: dict
    modality: str
    model_id: str
    image_size: dict
    mask: Optional[list] = None
    normalized_bbox: Optional[dict] = None
    coordinate_convention: str = "xyxy_pixels_exif_oriented"
    image_id: Optional[str] = None
    model_run_id: Optional[str] = None
    inference_ms: Optional[float] = None
    model_version: Optional[str] = None
    model_sha256: Optional[str] = None
    delta_C: Optional[float] = None
    area: Optional[float] = None
    model_conf: Optional[float] = None
    severity_band: Optional[str] = None
    severity_status: str = "UNVALIDATED"
    detection_source: Optional[str] = None
    geometry_v2: Optional[dict] = None
    instance_id: Optional[str] = None
    model_framework: Optional[str] = None
    inference_timestamp: Optional[str] = None
    project_id: Optional[str] = None
    job_id: Optional[str] = None
    prediction_provenance: Optional[dict] = None

    def to_dict(self):
        return asdict(self)

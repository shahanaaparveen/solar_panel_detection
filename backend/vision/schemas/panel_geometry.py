"""Versioned, image-pixel geometry contract with legacy ring conversion."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Any


GEOMETRY_VERSION = "solar-inspect.geometry.v1"
COORDINATE_SPACE = "image_pixels_exif_oriented"


def _ring(value: Any, *, width: int | None, height: int | None) -> list[list[float]]:
    if not isinstance(value, (list, tuple)) or len(value) < 3:
        raise ValueError("A polygon ring requires at least three [x, y] points.")
    result = []
    for point in value:
        if not isinstance(point, (list, tuple)) or len(point) < 2:
            raise ValueError("Each polygon coordinate must be an [x, y] pair.")
        x, y = float(point[0]), float(point[1])
        if not isfinite(x) or not isfinite(y):
            raise ValueError("Polygon coordinates must be finite.")
        if width is not None and not 0 <= x <= width:
            raise ValueError("Polygon x coordinate lies outside the source image.")
        if height is not None and not 0 <= y <= height:
            raise ValueError("Polygon y coordinate lies outside the source image.")
        result.append([x, y])
    if len({(point[0], point[1]) for point in result}) < 3:
        raise ValueError("A polygon ring must contain at least three distinct points.")
    area2 = sum(result[i][0] * result[(i + 1) % len(result)][1] -
                result[(i + 1) % len(result)][0] * result[i][1]
                for i in range(len(result)))
    if abs(area2) <= 1e-9:
        raise ValueError("Polygon ring has zero area.")
    return result


def normalize_instance_geometry(value: Any, *, image_width: int | None = None,
                                image_height: int | None = None) -> dict | None:
    """Normalize legacy one-ring lists or the canonical Polygon/MultiPolygon object.

    Rings use continuous pixel coordinates with origin at top-left. The right and
    bottom frame bounds are exclusive for array indexing, but polygon vertices
    may lie on x=width/y=height. Winding is preserved; it is not semantically
    significant because holes are explicit.
    """
    if value is None:
        return None
    if isinstance(value, (list, tuple)):
        exterior = _ring(value, width=image_width, height=image_height)
        return {
            "geometry_type": "Polygon", "geometry_version": GEOMETRY_VERSION,
            "coordinate_space": COORDINATE_SPACE,
            "image_width": image_width, "image_height": image_height,
            "polygons": [{"exterior": exterior, "holes": []}], "transform_history": [],
            "bbox_xyxy": _bbox([exterior]), "mask_reference": None,
        }
    if not isinstance(value, dict):
        raise ValueError("Geometry must be a legacy ring or a versioned geometry object.")
    if value.get("geometry_version") != GEOMETRY_VERSION:
        raise ValueError("Unsupported or missing geometry_version.")
    coordinate_space = value.get("coordinate_space")
    if coordinate_space not in {COORDINATE_SPACE, "tile_pixels"}:
        raise ValueError("Unsupported or missing coordinate_space.")
    width = value.get("image_width", image_width)
    height = value.get("image_height", image_height)
    if width is None or height is None or int(width) <= 0 or int(height) <= 0:
        raise ValueError("Versioned geometry requires positive image_width and image_height.")
    width, height = int(width), int(height)
    source_width = value.get("source_image_width")
    source_height = value.get("source_image_height")
    tile_origin = value.get("tile_origin_xy")
    if coordinate_space == "tile_pixels":
        if not isinstance(tile_origin, (list, tuple)) or len(tile_origin) != 2:
            raise ValueError("tile_pixels geometry requires tile_origin_xy.")
        tile_origin = [int(tile_origin[0]), int(tile_origin[1])]
        if source_width is None or source_height is None or int(source_width) <= 0 or int(source_height) <= 0:
            raise ValueError("tile_pixels geometry requires source image dimensions.")
        source_width, source_height = int(source_width), int(source_height)
        if (tile_origin[0] < 0 or tile_origin[1] < 0 or
                tile_origin[0] + width > source_width or tile_origin[1] + height > source_height):
            raise ValueError("Tile origin and size must fit in the source image.")
    elif source_width is not None or source_height is not None or tile_origin is not None:
        raise ValueError("Image-pixel geometry cannot include tile-only coordinate metadata.")
    if coordinate_space != "tile_pixels" and image_width is not None and width != int(image_width):
        raise ValueError("Geometry image_width disagrees with the source image.")
    if coordinate_space != "tile_pixels" and image_height is not None and height != int(image_height):
        raise ValueError("Geometry image_height disagrees with the source image.")
    declared_type = value.get("geometry_type")
    if declared_type not in {"Polygon", "MultiPolygon"}:
        raise ValueError("geometry_type must be Polygon or MultiPolygon.")
    raw_polygons = value.get("polygons")
    if not isinstance(raw_polygons, list) or not raw_polygons:
        raise ValueError("Geometry polygons must be a non-empty list.")
    polygons = []
    for polygon in raw_polygons:
        if not isinstance(polygon, dict):
            raise ValueError("Each polygon must provide exterior and optional holes.")
        exterior = _ring(polygon.get("exterior"), width=width, height=height)
        holes = [_ring(hole, width=width, height=height) for hole in polygon.get("holes", [])]
        polygons.append({"exterior": exterior, "holes": holes})
    geometry_type = "Polygon" if len(polygons) == 1 else "MultiPolygon"
    transform_history = value.get("transform_history") or []
    if not isinstance(transform_history, list) or any(not isinstance(item, dict) for item in transform_history):
        raise ValueError("transform_history must be a list of operation objects.")
    mask_ref = value.get("mask_reference")
    if mask_ref is not None and not isinstance(mask_ref, dict):
        raise ValueError("mask_reference must be an object or null.")
    if mask_ref is not None:
        required = {"encoding", "path", "width", "height", "sha256", "model_id",
                    "model_version", "source_image_id", "geometry_version"}
        if not required.issubset(mask_ref):
            raise ValueError("mask_reference is missing encoding, dimensions, checksum or provenance.")
        if mask_ref["encoding"] != "npz-zlib-uint8-binary-v1":
            raise ValueError("mask_reference has an unsupported encoding.")
        if int(mask_ref["width"]) != width or int(mask_ref["height"]) != height:
            raise ValueError("mask_reference dimensions must match the source image.")
        if mask_ref["geometry_version"] != GEOMETRY_VERSION:
            raise ValueError("mask_reference geometry_version does not match this contract.")
        checksum = str(mask_ref["sha256"])
        if len(checksum) != 64 or any(ch not in "0123456789abcdef" for ch in checksum.lower()):
            raise ValueError("mask_reference sha256 must be a 64-character hex digest.")
        from pathlib import PurePosixPath
        path = PurePosixPath(str(mask_ref["path"]))
        if path.is_absolute() or ".." in path.parts:
            raise ValueError("mask_reference path must be relative to configured storage root.")
    bounds = _bbox([ring for polygon in polygons for ring in [polygon["exterior"]]])
    declared_bbox = value.get("bbox_xyxy")
    if declared_bbox is not None:
        parsed = [float(item) for item in declared_bbox]
        if len(parsed) != 4 or any(not isfinite(item) for item in parsed) or parsed[2] <= parsed[0] or parsed[3] <= parsed[1]:
            raise ValueError("bbox_xyxy must contain four finite coordinates.")
        if parsed[0] < 0 or parsed[1] < 0 or parsed[2] > width or parsed[3] > height:
            raise ValueError("bbox_xyxy lies outside the source image.")
        if parsed[0] > bounds[0] or parsed[1] > bounds[1] or parsed[2] < bounds[2] or parsed[3] < bounds[3]:
            raise ValueError("bbox_xyxy must enclose all polygon components.")
        bounds = parsed
    return {
        "geometry_type": geometry_type, "geometry_version": GEOMETRY_VERSION,
        "coordinate_space": coordinate_space, "image_width": width,
        "image_height": height, "polygons": polygons,
        "bbox_xyxy": bounds, "mask_reference": mask_ref,
        "transform_history": list(transform_history),
        **({"source_image_width": source_width, "source_image_height": source_height,
            "tile_origin_xy": tile_origin} if coordinate_space == "tile_pixels" else {}),
    }


def _bbox(rings: list[list[list[float]]]) -> list[float]:
    points = [point for ring in rings for point in ring]
    return [min(p[0] for p in points), min(p[1] for p in points),
            max(p[0] for p in points), max(p[1] for p in points)]


def coco_xywh_to_xyxy(bbox: list[float] | tuple[float, ...]) -> list[float]:
    """Convert COCO pixel [x, y, width, height] to half-open pixel xyxy."""
    if len(bbox) != 4:
        raise ValueError("COCO XYWH bbox must contain four numbers.")
    x, y, width, height = map(float, bbox)
    if not all(isfinite(value) for value in (x, y, width, height)) or width <= 0 or height <= 0:
        raise ValueError("COCO XYWH bbox must be finite with positive width/height.")
    return [x, y, x + width, y + height]


def xyxy_to_coco_xywh(bbox: list[float] | tuple[float, ...]) -> list[float]:
    if len(bbox) != 4:
        raise ValueError("XYXY bbox must contain four numbers.")
    x1, y1, x2, y2 = map(float, bbox)
    if not all(isfinite(value) for value in (x1, y1, x2, y2)) or x2 <= x1 or y2 <= y1:
        raise ValueError("XYXY bbox must be finite with positive area.")
    return [x1, y1, x2 - x1, y2 - y1]


def normalized_yolo_xywh_to_xyxy(bbox: list[float] | tuple[float, ...], *,
                                 image_width: int, image_height: int) -> list[float]:
    """Convert normalized YOLO center-x/center-y/width/height to pixel xyxy."""
    if len(bbox) != 4 or image_width <= 0 or image_height <= 0:
        raise ValueError("YOLO conversion requires four values and positive image dimensions.")
    cx, cy, width, height = map(float, bbox)
    if not all(isfinite(value) for value in (cx, cy, width, height)) or width <= 0 or height <= 0:
        raise ValueError("Normalized YOLO bbox must be finite with positive size.")
    if not (0 <= cx <= 1 and 0 <= cy <= 1 and width <= 1 and height <= 1):
        raise ValueError("Normalized YOLO bbox values must be in [0, 1].")
    result = [(cx - width / 2) * image_width, (cy - height / 2) * image_height,
              (cx + width / 2) * image_width, (cy + height / 2) * image_height]
    if result[0] < 0 or result[1] < 0 or result[2] > image_width or result[3] > image_height:
        raise ValueError("Normalized YOLO bbox extends outside the image frame.")
    return result


def xyxy_to_normalized_yolo_xywh(bbox: list[float] | tuple[float, ...], *,
                                 image_width: int, image_height: int) -> list[float]:
    if image_width <= 0 or image_height <= 0:
        raise ValueError("YOLO conversion requires positive image dimensions.")
    if len(bbox) != 4:
        raise ValueError("XYXY bbox must contain four numbers.")
    x1, y1, x2, y2 = map(float, bbox)
    if not (0 <= x1 < x2 <= image_width and 0 <= y1 < y2 <= image_height):
        raise ValueError("XYXY bbox must lie inside the source image for normalization.")
    return [((x1 + x2) / 2) / image_width, ((y1 + y2) / 2) / image_height,
            (x2 - x1) / image_width, (y2 - y1) / image_height]


def geometry_rings(geometry: dict | None, *, include_holes: bool = False) -> list[list[list[float]]]:
    if not geometry:
        return []
    rings = []
    for polygon in geometry["polygons"]:
        rings.append(polygon["exterior"])
        if include_holes:
            rings.extend(polygon["holes"])
    return rings


def legacy_exterior(geometry: dict | None) -> list[list[float]] | None:
    """Return the first exterior for consumers that predate multi-ring support."""
    rings = geometry_rings(geometry)
    return rings[0] if rings else None


@dataclass(frozen=True)
class InstancePrediction:
    instance_id: str
    class_id: int
    class_name: str
    confidence: float
    bbox_xyxy: tuple[float, float, float, float]
    image_width: int
    image_height: int
    model_id: str
    model_version: str
    source_image_id: str
    inspection_id: str | None
    job_id: str | None
    geometry: dict | None
    inference_metadata: dict
    project_id: str | None = None
    model_framework: str | None = None
    checkpoint_sha256: str | None = None
    inference_timestamp: str | None = None
    prediction_provenance: dict | None = None

    def to_dict(self) -> dict:
        if not self.instance_id or not self.class_name or not self.model_id or not self.model_version:
            raise ValueError("Instance and model identity fields are required.")
        if not self.source_image_id:
            raise ValueError("Source image identity is required.")
        if not 0 <= float(self.confidence) <= 1:
            raise ValueError("confidence must be within [0, 1].")
        if self.image_width <= 0 or self.image_height <= 0:
            raise ValueError("Prediction image dimensions must be positive.")
        x1, y1, x2, y2 = map(float, self.bbox_xyxy)
        if not all(isfinite(v) for v in (x1, y1, x2, y2)) or x2 <= x1 or y2 <= y1:
            raise ValueError("bbox_xyxy must be finite positive-area image-pixel coordinates.")
        if x1 < 0 or y1 < 0 or x2 > self.image_width or y2 > self.image_height:
            raise ValueError("bbox_xyxy must lie inside the source image.")
        geometry = normalize_instance_geometry(self.geometry, image_width=self.image_width,
                                               image_height=self.image_height) if self.geometry else None
        if geometry and geometry["coordinate_space"] != COORDINATE_SPACE:
            raise ValueError("InstancePrediction geometry must be in original-image coordinates.")
        if geometry and geometry.get("mask_reference"):
            reference = geometry["mask_reference"]
            expected = {
                "model_id": self.model_id, "model_version": self.model_version,
                "source_image_id": self.source_image_id, "geometry_version": GEOMETRY_VERSION,
            }
            if any(reference.get(key) != value for key, value in expected.items()):
                raise ValueError("Mask reference provenance does not match its prediction.")
        if geometry and (x1 > geometry["bbox_xyxy"][0] or y1 > geometry["bbox_xyxy"][1]
                         or x2 < geometry["bbox_xyxy"][2] or y2 < geometry["bbox_xyxy"][3]):
            raise ValueError("Prediction bbox_xyxy must enclose geometry bounds.")
        polygons = geometry["polygons"] if geometry else []
        return {
            "instance_id": self.instance_id, "detection_id": self.instance_id,
            "class_id": int(self.class_id),
            "class_name": self.class_name, "confidence": float(self.confidence),
            "bbox": {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
            "bbox_xyxy": [x1, y1, x2, y2],
            "coordinate_convention": "xyxy_pixels_exif_oriented",
            "coordinate_space": COORDINATE_SPACE,
            "image_size": {"width": int(self.image_width), "height": int(self.image_height)},
            "geometry_v2": geometry, "model_id": self.model_id,
            "model_version": self.model_version, "image_id": self.source_image_id,
            "source_image_id": self.source_image_id,
            "inspection_id": self.inspection_id, "job_id": self.job_id,
            "project_id": self.project_id, "model_framework": self.model_framework,
            "checkpoint_sha256": self.checkpoint_sha256,
            "inference_timestamp": self.inference_timestamp,
            "polygon": polygons[0]["exterior"] if polygons else None,
            "polygons": polygons,
            "prediction_provenance": dict(self.prediction_provenance or {}),
            "inference_metadata": dict(self.inference_metadata),
            # Migration-free bridge: legacy code still sees a single exterior.
            "mask": legacy_exterior(geometry),
        }

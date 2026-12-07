"""Shared model inference conversion."""
from time import perf_counter
from PIL import Image, ImageOps
import numpy as np
import cv2
from ..models.model_registry import registry
from ..schemas.detection import Detection
from ..schemas.panel_geometry import normalize_instance_geometry
from .segmentation_geometry import tile_mask_to_image_geometry
from ..association.iou import box_iou
from uuid import uuid4
from datetime import datetime, timezone


def _tile_bounds(width, height, size=1024, overlap=0.2):
    stride = max(1, int(size * (1-overlap)))
    xs = list(range(0, max(1, width-size+1), stride))
    ys = list(range(0, max(1, height-size+1), stride))
    if not xs or xs[-1] + size < width: xs.append(max(0, width-size))
    if not ys or ys[-1] + size < height: ys.append(max(0, height-size))
    return [(x,y,min(width,x+size),min(height,y+size)) for y in ys for x in xs]


def _suppress_duplicates(detections, threshold=0.6):
    kept=[]
    for item in sorted(detections, key=lambda d:d["confidence"], reverse=True):
        if any(item["class_id"] == old["class_id"] and box_iou(item["bbox"], old["bbox"]) >= threshold for old in kept):
            continue
        kept.append(item)
    return kept


def prepare_model_input(image_rgb, color_space):
    """Convert EXIF-oriented RGB pixels using the role's resolved manifest contract."""
    rgb = np.ascontiguousarray(image_rgb)
    if color_space == "rgb":
        return rgb
    if color_space == "grayscale":
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        return np.repeat(gray[:, :, None], 3, axis=2)
    raise ValueError(f"Unsupported model color space: {color_space!r}")


def infer_array(role, image_array, modality, image_size=None, confidence=None):
    """Run tiled or full-frame model inference directly on an EXIF-oriented RGB numpy array."""
    entry = registry.get(role)
    config = entry["config"]
    settings = entry.get("settings") or registry._settings(role, config, entry.get("manifest", {}))
    model_input = prepare_model_input(image_array, settings["color_space"])
    effective_image_size = int(image_size or settings["image_size"])
    started = perf_counter()
    kwargs = {"source": None, "imgsz": effective_image_size,
              "conf": confidence if confidence is not None else settings["confidence"],
              "iou": settings["nms_iou"], "verbose": False}
    if config.device != "auto":
        kwargs["device"] = config.device
    height, width = model_input.shape[:2]
    tile_bounds = _tile_bounds(width, height, size=effective_image_size) if max(width, height) > effective_image_size * 1.5 else None
    sources = [
        (np.ascontiguousarray(model_input[y:y2, x:x2]), x, y)
        for x, y, x2, y2 in tile_bounds
    ] if tile_bounds else [(model_input, 0, 0)]
    output = []
    for source, offset_x, offset_y in sources:
        if entry.get("framework") == "mmdetection":
            # MMDetection's LoadImageFromNDArray pipeline expects BGR. Its
            # inference API rescales predicted masks back to this tile frame.
            rows = entry["model"].predict(np.ascontiguousarray(source[:, :, ::-1]))
            for row in rows:
                class_id = row["class_id"]
                score = row["confidence"]
                if class_id not in entry["names"] or not 0 <= score <= 1:
                    continue
                if score < (confidence if confidence is not None else settings["confidence"]):
                    continue
                box = np.asarray(row["bbox_xyxy"], dtype=float).reshape(-1)
                if len(box) != 4 or not np.isfinite(box).all():
                    continue
                x1, y1, x2, y2 = box.tolist()
                x1, x2 = max(0.0, min(float(width), x1 + offset_x)), max(0.0, min(float(width), x2 + offset_x))
                y1, y2 = max(0.0, min(float(height), y1 + offset_y)), max(0.0, min(float(height), y2 + offset_y))
                if x2 <= x1 or y2 <= y1:
                    continue
                geometry_v2 = tile_mask_to_image_geometry(
                    row["mask"], tile_origin=(offset_x, offset_y),
                    tile_size=(source.shape[1], source.shape[0]), image_size=(width, height),
                )
                if geometry_v2 is None:
                    continue
                polygon = geometry_v2["polygons"][0]["exterior"]
                detection = Detection(
                    class_id, entry["names"][class_id], float(score),
                    {"x1": x1, "y1": y1, "x2": x2, "y2": y2}, modality,
                    entry["manifest"].get("model_id", role), {"width": width, "height": height},
                    polygon, {"x1": x1 / width, "y1": y1 / height, "x2": x2 / width, "y2": y2 / height},
                    model_version=entry["settings"]["version"], model_sha256=entry["sha256"],
                    instance_id=uuid4().hex, geometry_v2=geometry_v2,
                    model_framework="mmdetection",
                    inference_timestamp=datetime.now(timezone.utc).isoformat(),
                    prediction_provenance={"adapter": "mmdet_mask_rcnn_v1", "coordinate_space": geometry_v2["coordinate_space"]},
                ).to_dict()
                detection["mask_geometry_status"] = "MASK_TO_GEOMETRY_CONVERTED"
                detection["polygons"] = geometry_v2["polygons"]
                detection["checkpoint_sha256"] = entry["sha256"]
                detection["source_image_id"] = detection.get("image_id")
                detection["bbox_xyxy"] = [x1, y1, x2, y2]
                output.append(detection)
            continue
        with entry["inference_lock"]:
            results = entry["model"].predict(**{**kwargs, "source": source})
        for result in results:
            boxes = getattr(result, "boxes", None)
            if boxes is None:
                continue
            masks = getattr(result, "masks", None)
            for index, box in enumerate(boxes):
                xyxy = box.xyxy[0].cpu().tolist()
                class_id = int(box.cls[0].item())
                if class_id not in entry["names"]:
                    continue
                x1 = max(0.0, min(float(width), float(xyxy[0]) + offset_x))
                y1 = max(0.0, min(float(height), float(xyxy[1]) + offset_y))
                x2 = max(0.0, min(float(width), float(xyxy[2]) + offset_x))
                y2 = max(0.0, min(float(height), float(xyxy[3]) + offset_y))
                if x2 <= x1 or y2 <= y1:
                    continue
                confidence_score = float(box.conf[0].item())
                if not 0 <= confidence_score <= 1:
                    continue
                polygon = None
                geometry_v2 = None
                mask_geometry_status = "NO_MASK"
                mask_geometry_error = None
                if masks is not None and getattr(masks, "data", None) is not None and index < len(masks.data):
                    try:
                        local_mask = masks.data[index].cpu().numpy() if hasattr(masks.data[index], "cpu") else np.asarray(masks.data[index])
                        geometry_v2 = tile_mask_to_image_geometry(
                            local_mask, tile_origin=(offset_x, offset_y),
                            tile_size=(source.shape[1], source.shape[0]),
                            image_size=(width, height),
                        )
                        polygon = (geometry_v2["polygons"][0]["exterior"]
                                   if geometry_v2 and geometry_v2["polygons"] else None)
                        mask_geometry_status = "MASK_TO_GEOMETRY_CONVERTED" if geometry_v2 else "EMPTY_MASK"
                    except (ValueError, TypeError) as exc:
                        mask_geometry_status = "GEOMETRY_CONVERSION_FAILED"
                        mask_geometry_error = str(exc)
                if geometry_v2 is None and masks is not None and index < len(getattr(masks, "xy", [])):
                    polygon = [[max(0.0, min(float(width), float(x) + offset_x)),
                                max(0.0, min(float(height), float(y) + offset_y))]
                               for x, y in masks.xy[index].tolist()]
                    if polygon:
                        try:
                            geometry_v2 = normalize_instance_geometry(
                                polygon, image_width=width, image_height=height
                            )
                            mask_geometry_status = ("POLYGON_FALLBACK_SINGLE_COMPONENT"
                                                    if mask_geometry_status != "GEOMETRY_CONVERSION_FAILED"
                                                    else mask_geometry_status)
                        except ValueError as exc:
                            mask_geometry_error = str(exc)
                bbox = {"x1": x1, "y1": y1, "x2": x2, "y2": y2}
                normalized = {"x1": x1 / width, "y1": y1 / height, "x2": x2 / width, "y2": y2 / height}
                detection = Detection(class_id, entry["names"][class_id], confidence_score,
                    bbox, modality, entry["manifest"].get("model_id", role),
                    {"width": width, "height": height}, polygon, normalized,
                    model_version=entry["manifest"].get("version", config.version),
                    model_sha256=entry["sha256"], instance_id=uuid4().hex).to_dict()
                if geometry_v2 is not None:
                    detection["geometry_v2"] = geometry_v2
                elif polygon:
                    try:
                        detection["geometry_v2"] = normalize_instance_geometry(
                            polygon, image_width=width, image_height=height
                        )
                    except ValueError:
                        # Preserve model output in `mask`; mapping will reject malformed geometry.
                        detection["geometry_v2"] = None
                detection["mask_geometry_status"] = mask_geometry_status
                if mask_geometry_error:
                    detection["mask_geometry_error"] = mask_geometry_error
                detection["model_framework"] = "ultralytics"
                detection["checkpoint_sha256"] = entry["sha256"]
                detection["detection_id"] = detection.get("instance_id")
                detection["bbox_xyxy"] = [x1, y1, x2, y2]
                detection["coordinate_space"] = "image_pixels_exif_oriented"
                detection["polygons"] = (detection.get("geometry_v2") or {}).get("polygons", [])
                detection["inference_timestamp"] = datetime.now(timezone.utc).isoformat()
                output.append(detection)
    # Cross-tile merge IoU is intentionally independent of the model's NMS IoU.
    return _suppress_duplicates(output), (perf_counter() - started) * 1000, settings["version"]


def infer(role, image_path, modality, image_size=None, confidence=None):
    with Image.open(image_path) as source:
        image_array = np.asarray(ImageOps.exif_transpose(source).convert("RGB"))
    return infer_array(role, image_array, modality, image_size=image_size, confidence=confidence)

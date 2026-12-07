"""Synthetic integration checks between inference records and mapping adapters."""
from threading import RLock
import json
import sys
import types
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from vision.config import ModelConfig
from backend.vision.inference import base_detector, panel_detector
from backend.evaluation import prediction_runner
from backend.vision.models.model_registry import ModelRegistry
from vision.association.spatial_matching import associate_defect


class _Scalar:
    def __init__(self, value):
        self.value = value

    def item(self):
        return self.value


class _Array:
    def __init__(self, value):
        self.value = value

    def cpu(self):
        return self

    def tolist(self):
        return self.value


class _Box:
    def __init__(self, bbox):
        self.xyxy = [_Array(bbox)]
        self.cls = [_Scalar(0)]
        self.conf = [_Scalar(0.93)]


class _Result:
    def __init__(self, image, boxes):
        self.orig_shape = image.shape[:2]
        self.boxes = boxes
        self.masks = None


def test_synthetic_tiled_inference_restores_original_coordinates(tmp_path, monkeypatch):
    image = np.zeros((1024, 2048, 3), dtype=np.uint8)
    image[100:140, 900:940] = (255, 20, 10)
    path = tmp_path / "tile-contract.png"
    Image.fromarray(image).save(path)

    class SyntheticDetector:
        def __init__(self):
            self.calls = []

        def predict(self, *, source, **kwargs):
            rgb = np.asarray(source)
            self.calls.append((rgb.copy(), kwargs))
            ys, xs = np.where(rgb[:, :, 0] > 20)
            boxes = [_Box([int(xs.min()), int(ys.min()), int(xs.max() + 1), int(ys.max() + 1)])] if len(xs) else []
            return [_Result(rgb, boxes)]

    model = SyntheticDetector()
    config = ModelConfig("thermal_defect_detection", path, "detect", "thermal",
                         image_size=1024, confidence=0.2, iou=0.5, device="auto")
    entry = {"config": config, "model": model, "names": {0: "hotspot"},
             "manifest": {"model_id": "synthetic-thermal", "version": "test-v1"}, "sha256": "c" * 64,
             "inference_lock": RLock()}
    monkeypatch.setattr(base_detector.registry, "get", lambda _role: entry)
    detections, _duration, version = base_detector.infer("thermal_defect_detection", path, "thermal")

    assert version == "test-v1"
    assert len(detections) == 1  # overlapping tile hits were deduplicated
    detection = detections[0]
    assert detection["bbox"] == {"x1": 900.0, "y1": 100.0, "x2": 940.0, "y2": 140.0}
    assert detection["normalized_bbox"]["x1"] == 900 / 2048
    assert detection["coordinate_convention"] == "xyxy_pixels_exif_oriented"
    assert detection["image_size"] == {"width": 2048, "height": 1024}
    assert model.calls[0][0].shape[2] == 3
    assert np.array_equal(model.calls[0][0][:, :, 0], model.calls[0][0][:, :, 1])
    assert model.calls[0][1]["imgsz"] == 1024
    assert model.calls[0][1]["conf"] == 0.2
    assert model.calls[0][1]["iou"] == 0.5

    # Evaluation uses the same inference entry point and therefore identical preprocessing/settings.
    model.calls.clear()
    prediction_runner.run_predictions("thermal_defect_detection", [{"image_id": "thermal", "image_path": path}])
    assert model.calls
    assert np.array_equal(model.calls[0][0][:, :, 0], model.calls[0][0][:, :, 1])
    assert model.calls[0][1]["imgsz"] == 1024
    assert model.calls[0][1]["conf"] == 0.2


def test_rgb_inference_preserves_rgb_pixels(tmp_path, monkeypatch):
    image = np.zeros((48, 64, 3), dtype=np.uint8)
    image[10:20, 15:25] = (240, 30, 5)
    path = tmp_path / "rgb.png"
    Image.fromarray(image).save(path)

    class RecordingModel:
        def __init__(self):
            self.source = None

        def predict(self, *, source, **_kwargs):
            self.source = np.asarray(source).copy()
            return [_Result(self.source, [])]

    config = ModelConfig("rgb_defect_detection", path, "detect", "rgb")
    model = RecordingModel()
    settings = {"image_size": 640, "confidence": 0.25, "nms_iou": 0.5,
                "color_space": "rgb", "task": "detect", "version": "rgb-v1",
                "normalization": "ultralytics_uint8_to_0_1"}
    entry = {"config": config, "model": model, "names": {0: "crack"}, "manifest": {},
             "settings": settings, "sha256": "f" * 64, "inference_lock": RLock()}
    monkeypatch.setattr(base_detector.registry, "get", lambda _role: entry)
    base_detector.infer("rgb_defect_detection", path, "rgb")
    assert np.array_equal(model.source, image)


def test_manifest_settings_reach_production_and_evaluation_predictors(tmp_path, monkeypatch):
    image = np.zeros((48, 64, 3), dtype=np.uint8)
    image[:, :32] = (200, 40, 20)
    path = tmp_path / "thermal.jpg"
    Image.fromarray(image).save(path)
    weights = tmp_path / "thermal.pt"
    weights.write_bytes(b"fixture-checkpoint")
    weights.with_suffix(".json").write_text(json.dumps({
        "role": "thermal_defect_detection", "modality": "thermal", "task": "detect",
        "version": "manifest-v1", "training_image_dimensions": [640, 640],
        "preprocessing": {"color_space": "bgr_to_gray_to_bgr", "imgsz": 640},
        "confidence_threshold": 0.20, "nms_threshold": 0.50,
        "class_ids": [0], "class_names": ["hotspot"],
    }), encoding="utf-8")

    class RecordingModel:
        names = {0: "hotspot"}

        def __init__(self):
            self.calls = []

        def predict(self, *, source, **kwargs):
            self.calls.append((np.asarray(source).copy(), kwargs))
            return [_Result(np.asarray(source), [])]

    model = RecordingModel()

    class FakeYOLO:
        names = {0: "hotspot"}

        def __init__(self, *_args, **kwargs):
            assert kwargs == {"task": "detect"}
            self.predict = model.predict

    monkeypatch.setitem(sys.modules, "ultralytics", types.SimpleNamespace(YOLO=FakeYOLO))
    for key in ("THERMAL_IMAGE_SIZE", "THERMAL_CONFIDENCE", "THERMAL_IOU", "THERMAL_COLOR_SPACE", "THERMAL_TASK"):
        monkeypatch.delenv(key, raising=False)
    resolved_registry = ModelRegistry({
        "thermal_defect_detection": ModelConfig("thermal_defect_detection", weights, "detect", "thermal")
    })
    monkeypatch.setattr(base_detector, "registry", resolved_registry)
    monkeypatch.setattr(prediction_runner, "registry", resolved_registry)

    base_detector.infer("thermal_defect_detection", path, "thermal")
    prediction_runner.run_predictions("thermal_defect_detection", [{"image_id": "thermal", "image_path": path}])
    assert len(model.calls) == 2
    for model_input, kwargs in model.calls:
        assert np.array_equal(model_input[:, :, 0], model_input[:, :, 1])
        assert np.array_equal(model_input[:, :, 1], model_input[:, :, 2])
        assert kwargs["imgsz"] == 640
        assert kwargs["conf"] == 0.20
        assert kwargs["iou"] == 0.50
    assert np.array_equal(model.calls[0][0], model.calls[1][0])


def test_synthetic_panel_adapter_namespaces_local_rows_and_exports_run_metadata(monkeypatch, tmp_path):
    config = ModelConfig("panel_detection", tmp_path / "panels.pt", "detect", "rgb")
    entry = {"target_class_ids": {0}}
    model_info = {"model_id": "synthetic-panel", "sha256": "a" * 64}
    monkeypatch.setattr(panel_detector, "infer", lambda *_args, **_kwargs: ([
        {"class_id": 0, "confidence": 0.9, "bbox": {"x1": 10, "y1": 10, "x2": 50, "y2": 50},
         "image_size": {"width": 100, "height": 80}},
    ], 3.2, "panel-v1"))
    monkeypatch.setattr(panel_detector.registry, "get", lambda _role: entry)
    monkeypatch.setattr(panel_detector.registry, "describe", lambda _role: model_info)
    first = panel_detector.detect_panels("synthetic.png", image_id="image-a")
    second = panel_detector.detect_panels("synthetic.png", image_id="image-b")
    assert first["panels"][0]["panel_id"].endswith("R01C01")
    assert first["panels"][0]["panel_id"] != second["panels"][0]["panel_id"]
    assert first["panels"][0]["image_id"] == "image-a"
    assert first["panels"][0]["model_sha256"] == "a" * 64
    assert first["panels"][0]["model_run_id"] == first["model_run_id"]
    assert first["panels"][0]["detection_id"]
    assert first["panels"][0]["class_id"] == 0
    assert first["panels"][0]["source_image_id"] == "image-a"
    assert first["panels"][0]["bbox_xyxy"] == [10.0, 10.0, 50.0, 50.0]


def test_synthetic_contract_detection_is_consumed_by_spatial_association():
    detection = {"image_id": "img-1", "model_run_id": "run-1", "model_id": "thermal-model",
        "model_version": "v1", "model_sha256": "b" * 64, "modality": "thermal",
        "class_id": 2, "class_name": "hotspot", "confidence": 0.92,
        "image_size": {"width": 100, "height": 100},
        "bbox": {"x1": 25, "y1": 25, "x2": 45, "y2": 45},
        "normalized_bbox": {"x1": 0.25, "y1": 0.25, "x2": 0.45, "y2": 0.45},
        "inference_ms": 5.1, "mask": None}
    panel = {"panel_id": "IMGimg-1-R01C01", "bbox": {"x1": 0, "y1": 0, "x2": 60, "y2": 60}}
    matched = associate_defect(detection, [panel])
    assert matched["panel_id"] == panel["panel_id"]
    assert matched["match_status"] == "MATCHED"

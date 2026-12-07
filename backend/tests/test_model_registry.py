"""Registry checks without loading heavyweight inference dependencies."""
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from vision.config import ModelConfig
from vision.models.model_registry import ModelRegistry, ModelUnavailable
from vision.models.model_manifest import REQUIRED_MANIFEST_FIELDS, sha256_file, validate_manifest


def test_missing_weights_are_reported_without_loading_ultralytics(tmp_path):
    config = ModelConfig("panel_detection", tmp_path / "missing.pt", "detect", "rgb")
    registry = ModelRegistry({"panel_detection": config})
    assert registry.readiness()["panel_detection"]["status"] == "MODEL_UNAVAILABLE"
    with pytest.raises(ModelUnavailable, match="weights unavailable"):
        registry.get("panel_detection")


def test_class_names_accept_lists_and_dictionaries():
    assert ModelRegistry._names(["module", "roof"]) == {0: "module", 1: "roof"}
    assert ModelRegistry._names({"0": "module", 1: "roof"}) == {0: "module", 1: "roof"}


def test_panel_target_classes_are_checked_against_model_names(tmp_path, monkeypatch):
    weights = tmp_path / "panels.pt"
    weights.write_bytes(b"test-placeholder")
    weights.with_suffix(".json").write_text('{"target_classes":["module"],"version":"test-v1"}', encoding="utf-8")

    class FakeYOLO:
        names = ["roof", "module"]

        def __init__(self, *_args, **_kwargs):
            pass

    monkeypatch.setitem(sys.modules, "ultralytics", types.SimpleNamespace(YOLO=FakeYOLO))
    config = ModelConfig("panel_detection", weights, "detect", "rgb")
    registry = ModelRegistry({"panel_detection": config})
    entry = registry.get("panel_detection")
    assert entry["target_class_ids"] == {1}
    assert registry.readiness()["panel_detection"]["version"] == "test-v1"


def test_manifest_inference_settings_and_environment_override_precedence(tmp_path, monkeypatch):
    weights = tmp_path / "thermal.pt"
    weights.write_bytes(b"thermal-checkpoint")
    manifest = {
        "role": "thermal_defect_detection",
        "modality": "thermal",
        "task": "segment",
        "version": "thermal-v2",
        "training_image_dimensions": [640, 640],
        "preprocessing": {"color_space": "bgr_to_gray_to_bgr", "imgsz": 640},
        "confidence_threshold": 0.20,
        "nms_threshold": 0.50,
    }
    weights.with_suffix(".json").write_text(__import__("json").dumps(manifest), encoding="utf-8")
    calls = []

    class FakeYOLO:
        names = {0: "hotspot"}

        def __init__(self, *_args, **kwargs):
            calls.append(kwargs)

    monkeypatch.setitem(sys.modules, "ultralytics", types.SimpleNamespace(YOLO=FakeYOLO))
    for key in ("THERMAL_IMAGE_SIZE", "THERMAL_CONFIDENCE", "THERMAL_IOU", "THERMAL_COLOR_SPACE", "THERMAL_TASK", "THERMAL_NORMALIZATION"):
        monkeypatch.delenv(key, raising=False)
    config = ModelConfig("thermal_defect_detection", weights, "detect", "thermal")
    registry = ModelRegistry({"thermal_defect_detection": config})
    entry = registry.get("thermal_defect_detection")
    assert calls == [{"task": "segment"}]
    assert entry["settings"] == {
        "image_size": 640,
        "confidence": 0.2,
        "nms_iou": 0.5,
        "color_space": "grayscale",
        "task": "segment",
        "version": "thermal-v2",
        "normalization": "ultralytics_uint8_to_0_1",
    }
    assert registry.describe("thermal_defect_detection")["image_size"] == 640

    monkeypatch.setenv("THERMAL_IMAGE_SIZE", "1280")
    monkeypatch.setenv("THERMAL_CONFIDENCE", "0.22")
    monkeypatch.setenv("THERMAL_IOU", "0.35")
    monkeypatch.setenv("THERMAL_COLOR_SPACE", "rgb")
    monkeypatch.setenv("THERMAL_TASK", "detect")
    monkeypatch.setenv("THERMAL_NORMALIZATION", "uint8_0_1")
    overridden = ModelRegistry({"thermal_defect_detection": config}).get("thermal_defect_detection")
    assert overridden["settings"]["image_size"] == 1280
    assert overridden["settings"]["confidence"] == 0.22
    assert overridden["settings"]["nms_iou"] == 0.35
    assert overridden["settings"]["color_space"] == "rgb"
    assert overridden["settings"]["task"] == "detect"
    assert overridden["settings"]["normalization"] == "ultralytics_uint8_to_0_1"


def test_registry_rejects_manifest_class_names_assigned_to_wrong_ids(tmp_path, monkeypatch):
    weights = tmp_path / "multi.pt"
    weights.write_bytes(b"multi-class-checkpoint")
    weights.with_suffix(".json").write_text(
        '{"class_names":["crack","hotspot"],"class_ids":[0,1]}', encoding="utf-8",
    )

    class FakeYOLO:
        names = {0: "hotspot", 1: "crack"}

        def __init__(self, *_args, **_kwargs):
            pass

    monkeypatch.setitem(sys.modules, "ultralytics", types.SimpleNamespace(YOLO=FakeYOLO))
    registry = ModelRegistry({"rgb_defect_detection": ModelConfig(
        "rgb_defect_detection", weights, "detect", "rgb",
    )})
    with pytest.raises(ModelUnavailable, match="class_names ID mapping"):
        registry.get("rgb_defect_detection")


def test_manifest_validation_checks_required_metadata_thresholds_and_checksum(tmp_path):
    weights = tmp_path / "detector.pt"
    weights.write_bytes(b"checkpoint")
    manifest = {field: "metadata" for field in REQUIRED_MANIFEST_FIELDS}
    manifest.update({"role": "thermal_defect_detection", "checkpoint_path": "detector.pt",
        "sha256": sha256_file(weights), "class_ids": [0], "class_names": ["hotspot"],
        "training_image_dimensions": [4000, 3000], "confidence_threshold": 0.4,
        "nms_threshold": 0.5})
    assert validate_manifest(manifest, weights, "thermal_defect_detection", {0: "hotspot"}) == []
    manifest["class_ids"] = [0, 1]
    manifest["class_names"] = ["other", "hotspot"]
    assert any("class_names ID mapping" in error for error in validate_manifest(
        manifest, weights, "thermal_defect_detection", {0: "hotspot", 1: "other"},
    ))
    manifest["class_ids"] = [0]
    manifest["class_names"] = ["hotspot"]
    manifest["sha256"] = "wrong"
    manifest["confidence_threshold"] = 1.5
    errors = validate_manifest(manifest, weights, "thermal_defect_detection", {0: "hotspot"})
    assert any("64 hexadecimal" in error for error in errors)
    assert any("confidence_threshold" in error for error in errors)

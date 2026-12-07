import json
import sys
import types
from pathlib import Path

import numpy as np
import pytest

from vision.config import ModelConfig
from vision.inference.base_detector import infer_array
from vision.models.mmdetection_adapter import MMDetectionMaskRCNNAdapter, MMDetectionUnavailable
from vision.models.model_manifest import sha256_file
from vision.models.model_registry import ModelRegistry, ModelUnavailable


def test_missing_mmdet_assets_are_explicit_and_do_not_import_framework(tmp_path, monkeypatch):
    monkeypatch.setattr("vision.models.mmdetection_adapter.importlib.util.find_spec", lambda _name: None)
    config_file = tmp_path / "config.py"
    config_file.write_text("# config", encoding="utf-8")
    config = ModelConfig("panel_detection", tmp_path / "missing.pth", "segment", "rgb",
                         framework="mmdetection", inference_config=config_file)
    registry = ModelRegistry({"panel_detection": config})
    assert registry.readiness()["panel_detection"]["status"] == "MODEL_UNAVAILABLE"
    with pytest.raises(ModelUnavailable, match="CHECKPOINT_UNAVAILABLE"):
        registry.get("panel_detection")
    assert "mmdet" not in sys.modules


def test_checkpoint_manifest_requires_final_role_hash_and_approved_paths(tmp_path, monkeypatch):
    checkpoint = tmp_path / "panel.pth"
    checkpoint.write_bytes(b"realistic-test-bytes")
    config = tmp_path / "mask_rcnn.py"
    config.write_text("# test config", encoding="utf-8")
    manifest = {"role": "panel_detection", "framework": "mmdetection",
                "architecture": "Mask R-CNN ResNet-50 FPN", "training_status": "final_fit",
                "checkpoint_sha256": sha256_file(checkpoint), "class_names": ["pv_panel"],
                "config_sha256": sha256_file(config), "version": "test-only"}
    checkpoint.with_suffix(".json").write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch.setattr("vision.models.mmdetection_adapter.importlib.util.find_spec", lambda _name: object())
    adapter = MMDetectionMaskRCNNAdapter(config, checkpoint, approved_root=tmp_path)
    assert adapter.status() == {"status": "AVAILABLE", "reason": None}
    assert adapter.manifest["training_status"] == "final_fit"
    manifest["training_status"] = "pretrained_backbone_only"
    checkpoint.with_suffix(".json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(MMDetectionUnavailable, match="final_fit"):
        adapter._read_manifest()
    outside = tmp_path.parent / "outside.py"
    outside.write_text("# outside", encoding="utf-8")
    unsafe = MMDetectionMaskRCNNAdapter(outside, checkpoint, approved_root=tmp_path)
    with pytest.raises(MMDetectionUnavailable, match="approved"):
        unsafe._read_manifest()


def test_registry_reports_runtime_unavailable_when_valid_assets_exist(tmp_path, monkeypatch):
    checkpoint = tmp_path / "model.pth"
    checkpoint.write_bytes(b"checkpoint")
    config_path = tmp_path / "config.py"
    config_path.write_text("# config", encoding="utf-8")
    manifest = {"role": "panel_detection", "framework": "mmdetection",
                "architecture": "Mask R-CNN ResNet-50 FPN", "training_status": "final_fit",
                "checkpoint_sha256": sha256_file(checkpoint), "config_sha256": sha256_file(config_path),
                "class_names": ["pv_panel"]}
    checkpoint.with_suffix(".json").write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch.setattr("vision.models.mmdetection_adapter.importlib.util.find_spec", lambda _name: None)
    config = ModelConfig("panel_detection", checkpoint, "segment", "rgb",
                         framework="mmdetection", inference_config=config_path)
    readiness = ModelRegistry({"panel_detection": config}).readiness()["panel_detection"]
    assert readiness["status"] == "ENVIRONMENT_UNAVAILABLE"
    assert readiness["reason"] == "MMDETECTION_RUNTIME_UNAVAILABLE"


def test_mmdet_masks_follow_shared_actual_mask_geometry_contract(monkeypatch):
    mask = np.zeros((16, 20), dtype=np.uint8)
    mask[2:10, 3:9] = 1
    mask[4:7, 5:7] = 0
    mask[11:14, 14:18] = 1

    class Provider:
        def predict(self, _bgr):
            return [{"bbox_xyxy": [3, 2, 18, 14], "confidence": 0.91,
                     "class_id": 0, "mask": mask}]

    entry = {"config": ModelConfig("panel_detection", Path("unused"), "segment", "rgb"),
             "settings": {"color_space": "rgb", "image_size": 32, "confidence": 0.2,
                          "nms_iou": 0.5, "version": "mmdet-test-v1"},
             "model": Provider(), "framework": "mmdetection", "names": {0: "pv_panel"},
             "manifest": {"model_id": "fixture-only"}, "sha256": "a" * 64,
             "target_class_ids": {0}}
    monkeypatch.setattr("vision.inference.base_detector.registry.get", lambda _role: entry)
    rows, _elapsed, _version = infer_array("panel_detection", np.zeros((16, 20, 3), dtype=np.uint8), "rgb")
    assert len(rows) == 1
    row = rows[0]
    assert row["model_framework"] == "mmdetection"
    assert row["checkpoint_sha256"] == "a" * 64
    assert row["geometry_v2"]["geometry_type"] == "MultiPolygon"
    assert len(row["geometry_v2"]["polygons"]) == 2
    assert sum(len(poly["holes"]) for poly in row["geometry_v2"]["polygons"]) == 1
    assert row["bbox_xyxy"] == [3.0, 2.0, 18.0, 14.0]

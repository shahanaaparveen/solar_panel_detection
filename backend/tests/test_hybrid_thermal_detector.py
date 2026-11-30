"""Unit tests for the hybrid radiometric + YOLO thermal hotspot detector."""
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from vision.config import get_hybrid_thermal_config
from vision.inference import hybrid_thermal_detector as htd
from vision.inference import inference_pipeline, thermal_detector
from vision.models.model_manifest import REQUIRED_MANIFEST_FIELDS, validate_manifest
from vision.registration.image_alignment import align_thermal_translation


def _synthetic_scene_array(
    *,
    hot_in_panel: tuple[int, int, int, int, float] | None = None,
    hot_outside: tuple[int, int, int, int, float] | None = None,
    seed: int = 7,
) -> np.ndarray:
    """Create 128x128 temp array with smooth panel block (40C) and rough ground (55C +- 2.5C)."""
    rng = np.random.default_rng(seed)
    arr = 55.0 + rng.normal(0.0, 2.5, size=(128, 128)).astype(np.float32)
    # Smooth panel region: rows 10..95, cols 10..115
    arr[10:95, 10:115] = 40.0
    if hot_in_panel is not None:
        x1, y1, x2, y2, delta = hot_in_panel
        arr[y1:y2, x1:x2] = 40.0 + delta
    if hot_outside is not None:
        x1, y1, x2, y2, delta = hot_outside
        arr[y1:y2, x1:x2] = 55.0 + delta
    return arr


def test_default_feature_flag_is_false(monkeypatch):
    monkeypatch.delenv("HYBRID_THERMAL_ENABLED", raising=False)
    assert get_hybrid_thermal_config()["enabled"] is False


def test_synthetic_known_hot_patch_found_with_band_and_unvalidated():
    arr = _synthetic_scene_array(hot_in_panel=(45, 40, 51, 45, 9.5))  # 6x5 = 30 px >= 12, +9.5C -> HIGH
    cfg = {**get_hybrid_thermal_config(), "bg_kernel": 31, "delta_threshold_c": 3.0, "min_area_raw_px": 12}
    dets, mask_info = htd.detect_hotspots_from_temperature(
        arr, output_size=(256, 256), cfg=cfg,
    )
    assert mask_info["cooler"] is True
    assert len(dets) == 1
    d = dets[0]
    assert d["severity_status"] == "UNVALIDATED"
    assert d["severity_band"] == "HIGH"
    assert d["delta_C"] >= 9.0
    assert d["area"] >= 12.0
    assert d["model_conf"] is None
    assert d["bbox"] == {"x1": 90.0, "y1": 80.0, "x2": 102.0, "y2": 90.0}


def test_synthetic_flat_array_returns_none():
    flat = np.full((128, 128), 42.0, dtype=np.float32)
    cfg = {**get_hybrid_thermal_config(), "bg_kernel": 31, "delta_threshold_c": 3.0, "min_area_raw_px": 12}
    dets, _ = htd.detect_hotspots_from_temperature(flat, cfg=cfg)
    assert dets == []


def test_synthetic_patch_outside_panel_mask_ignored():
    arr = _synthetic_scene_array(hot_outside=(40, 108, 48, 114, 15.0))  # rows 108..114 are ground outside [10:95]
    cfg = {**get_hybrid_thermal_config(), "bg_kernel": 31, "delta_threshold_c": 3.0, "min_area_raw_px": 12}
    dets, _ = htd.detect_hotspots_from_temperature(arr, cfg=cfg)
    assert dets == []


def test_synthetic_glare_single_pixel_below_min_area():
    arr = _synthetic_scene_array(hot_in_panel=(55, 50, 56, 51, 20.0))  # 1 px hotspot
    cfg = {**get_hybrid_thermal_config(), "bg_kernel": 31, "delta_threshold_c": 3.0, "min_area_raw_px": 12}
    dets, _ = htd.detect_hotspots_from_temperature(arr, cfg=cfg)
    assert dets == []


def test_severity_band_placeholders():
    bands = get_hybrid_thermal_config()["severity_bands"]
    assert htd.classify_severity_band(2.9, bands) is None
    assert htd.classify_severity_band(3.0, bands) == "LOW"
    assert htd.classify_severity_band(4.99, bands) == "LOW"
    assert htd.classify_severity_band(5.0, bands) == "MEDIUM"
    assert htd.classify_severity_band(7.99, bands) == "MEDIUM"
    assert htd.classify_severity_band(8.0, bands) == "HIGH"


def test_routing_t_vs_v_and_rgb_unavailable(tmp_path, monkeypatch):
    t_img = tmp_path / "DJI_20260624124306_0001_T.JPG"
    v_img = tmp_path / "DJI_20260624124306_0001_V.JPG"
    Image.new("RGB", (64, 48), (40, 40, 40)).save(t_img)
    Image.new("RGB", (64, 48), (120, 140, 160)).save(v_img)

    # Isolate MODELS_DIR to empty folder so RGB stays MODEL_UNAVAILABLE regardless of installed thermal weights
    monkeypatch.setattr(inference_pipeline, "detect_thermal", lambda *_a, **_kw: ([], 1.0, "v-test"))
    monkeypatch.setenv("HYBRID_THERMAL_ENABLED", "false")

    res_v_thermal = inference_pipeline.analyze_image(v_img, "thermal")
    assert res_v_thermal["detections"] == []
    assert res_v_thermal["status"] == "SKIPPED_NON_THERMAL"

    res_t_rgb = inference_pipeline.analyze_image(t_img, "rgb")
    assert res_t_rgb["detections"] == []
    assert res_t_rgb["status"] == "SKIPPED_THERMAL_IN_RGB"

    # Direct detect_thermal call on _V frame must also return no detections
    dets_v, _, _ = thermal_detector.detect_thermal(v_img, hybrid=True)
    assert dets_v == []

    # Real RGB _V frame on rgb modality hits registry -> MODEL_UNAVAILABLE when rgb weights missing
    res_v_rgb = inference_pipeline.analyze_image(v_img, "rgb")
    assert res_v_rgb["status"] == "MODEL_UNAVAILABLE"
    assert res_v_rgb["detections"] == []


def test_sdk_missing_and_cli_failure_fallback_to_grayscale_yolo(tmp_path, monkeypatch):
    t_img = tmp_path / "DJI_20260624124306_0001_T.JPG"
    Image.new("RGB", (1280, 1024), (90, 20, 140)).save(t_img)

    fake_yolo = [{
        "class_id": 0, "class_name": "hotspot", "confidence": 0.42,
        "bbox": {"x1": 100.0, "y1": 200.0, "x2": 120.0, "y2": 216.0},
        "modality": "thermal", "model_id": "thermal_defect_detection",
        "image_size": {"width": 1280, "height": 1024}, "mask": None,
        "normalized_bbox": {"x1": 100 / 1280, "y1": 200 / 1024, "x2": 120 / 1280, "y2": 216 / 1024},
        "coordinate_convention": "xyxy_pixels_exif_oriented",
    }]

    seen_sources = []

    def fake_infer(role, path_arg, modality, **_kw):
        seen_sources.append((role, Path(path_arg), modality))
        return fake_yolo, 4.5, "v2"

    monkeypatch.setenv("HYBRID_THERMAL_ENABLED", "true")
    monkeypatch.delenv("DJI_TSDK_DIR", raising=False)
    monkeypatch.setattr(htd, "infer", fake_infer)

    res = inference_pipeline.analyze_image(t_img, "thermal")
    assert res["status"] == "COMPLETED"
    assert res["radiometric_status"] == "FALLBACK_MODEL_ONLY"
    assert "SDK unavailable" in res["message"]
    assert len(res["detections"]) == 1
    det = res["detections"][0]
    assert det["delta_C"] is None
    assert det["model_conf"] == 0.42
    assert det["severity_band"] is None
    assert det["severity_status"] == "UNVALIDATED"
    assert len(seen_sources) == 1 and seen_sources[0][1].name.endswith("_gray.png")

    # Also verify non-zero subprocess CLI failure does not crash and falls back cleanly
    fake_sdk = tmp_path / "sdk"
    cli_path = fake_sdk / "utility" / "bin" / ("windows" if sys.platform.startswith("win") else "linux") / "release_x64" / ("dji_irp.exe" if sys.platform.startswith("win") else "dji_irp")
    cli_path.parent.mkdir(parents=True, exist_ok=True)
    cli_path.write_bytes(b"stub")
    monkeypatch.setenv("DJI_TSDK_DIR", str(fake_sdk))
    monkeypatch.setattr(
        htd.subprocess, "run",
        lambda *_a, **_kw: subprocess.CompletedProcess(["dji_irp"], 2, "", "unsupported format"),
    )
    res_fail = inference_pipeline.analyze_image(t_img, "thermal")
    assert res_fail["status"] == "COMPLETED"
    assert res_fail["radiometric_status"] == "FALLBACK_MODEL_ONLY"
    assert "CLI failed" in res_fail["message"]
    assert len(res_fail["detections"]) == 1


def test_mocked_cli_end_to_end_schema_and_yolo_confirmation(tmp_path, monkeypatch):
    t_img = tmp_path / "DJI_20260624124306_0055_T.JPG"
    Image.new("RGB", (1280, 1024), (30, 0, 80)).save(t_img)

    # Synthetic 512x640 temp array with smooth panel region + 6x5 (+10C) patch at raw [200:206, 150:155]
    rng = np.random.default_rng(11)
    temp_512 = 55.0 + rng.normal(0.0, 2.5, size=(512, 640)).astype(np.float32)
    temp_512[50:400, 60:580] = 40.0
    temp_512[150:156, 200:208] = 51.0  # 8x6 = 48 raw px, +11C -> 1280x1024 box (400, 300, 416, 312)

    fake_sdk = tmp_path / "sdk"
    cli_path = fake_sdk / "utility" / "bin" / ("windows" if sys.platform.startswith("win") else "linux") / "release_x64" / ("dji_irp.exe" if sys.platform.startswith("win") else "dji_irp")
    cli_path.parent.mkdir(parents=True, exist_ok=True)
    cli_path.write_bytes(b"stub")

    def fake_subprocess_run(cmd, **_kw):
        out_idx = cmd.index("-o") + 1
        Path(cmd[out_idx]).write_bytes(temp_512.astype("<f4").tobytes())
        return subprocess.CompletedProcess(cmd, 0, "ok", "")

    fake_yolo = [{
        "class_id": 0, "class_name": "hotspot", "confidence": 0.37,
        "bbox": {"x1": 399.0, "y1": 299.0, "x2": 417.0, "y2": 313.0},
        "modality": "thermal", "model_id": "thermal_defect_detection",
        "image_size": {"width": 1280, "height": 1024}, "mask": None,
        "normalized_bbox": {"x1": 399 / 1280, "y1": 299 / 1024, "x2": 417 / 1280, "y2": 313 / 1024},
        "coordinate_convention": "xyxy_pixels_exif_oriented",
    }]

    monkeypatch.setenv("HYBRID_THERMAL_ENABLED", "true")
    monkeypatch.setenv("DJI_TSDK_DIR", str(fake_sdk))
    monkeypatch.setattr(htd.subprocess, "run", fake_subprocess_run)
    monkeypatch.setattr(htd, "infer", lambda *_a, **_kw: (fake_yolo, 3.0, "v2"))

    res = inference_pipeline.analyze_image(t_img, "thermal")
    assert res["status"] == "COMPLETED"
    assert res["radiometric_status"] == "RADIOMETRIC_HYBRID"
    assert len(res["detections"]) == 1
    det = res["detections"][0]
    assert det["bbox"] == {"x1": 400.0, "y1": 300.0, "x2": 416.0, "y2": 312.0}
    assert det["delta_C"] >= 10.0
    assert det["area"] == 48.0
    assert det["model_conf"] == 0.37
    assert det["severity_band"] == "HIGH"
    assert det["severity_status"] == "UNVALIDATED"
    assert det["detection_source"] == "hybrid_confirmed"


def test_thermal_manifest_json_metadata_present():
    manifest_path = Path(__file__).resolve().parents[1] / "models" / "thermal_defects.json"
    assert manifest_path.is_file()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for field in REQUIRED_MANIFEST_FIELDS:
        assert field in manifest


def test_installed_thermal_manifest_validates_against_weights():
    weights = Path(__file__).resolve().parents[1] / "models" / "thermal_defects.pt"
    manifest_path = weights.with_suffix(".json")
    if not weights.is_file():
        pytest.skip("thermal_defects.pt weights are gitignored in CI checkouts")
    assert manifest_path.is_file()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    errors = validate_manifest(manifest, weights, "thermal_defect_detection", {0: "hotspot"})
    assert errors == []


def test_dual_gate_filters_unconfirmed_low_delta_but_keeps_yolo_confirmed():
    arr = _synthetic_scene_array(hot_in_panel=(45, 40, 52, 46, 3.8))  # +3.8C (<5C unconfirmed floor)
    cfg = {
        **get_hybrid_thermal_config(),
        "bg_kernel": 31,
        "delta_threshold_c": 3.0,
        "unconfirmed_delta_c": 5.0,
        "min_area_raw_px": 12,
    }
    dets_unconf, _ = htd.detect_hotspots_from_temperature(arr, output_size=(128, 128), yolo_detections=[], cfg=cfg)
    assert dets_unconf == []

    yolo_match = [{
        "bbox": {"x1": 45.0, "y1": 40.0, "x2": 52.0, "y2": 46.0},
        "confidence": 0.34,
    }]
    dets_conf, _ = htd.detect_hotspots_from_temperature(arr, output_size=(128, 128), yolo_detections=yolo_match, cfg=cfg)
    assert len(dets_conf) == 1
    assert dets_conf[0]["detection_source"] == "hybrid_confirmed"
    assert dets_conf[0]["severity_band"] == "LOW"
    assert dets_conf[0]["severity_status"] == "UNVALIDATED"


def test_fast_reflect_median_matches_exact_on_candidates():
    arr = _synthetic_scene_array(hot_in_panel=(45, 40, 52, 46, 7.5))
    mask, _ = htd.build_refined_panel_mask(arr)
    exact = htd.masked_median_delta(arr, mask, 31, min_delta_c=None)
    fast = htd.masked_median_delta(arr, mask, 31, min_delta_c=3.0)
    hot = (mask == 1) & (exact >= 3.0)
    assert np.array_equal(hot, (mask == 1) & (fast >= 3.0))
    assert float(np.max(np.abs(exact[hot] - fast[hot]))) < 1e-5


def test_align_thermal_translation_recovers_shift(tmp_path):
    rng = np.random.default_rng(7)
    base = np.zeros((256, 320), dtype=np.uint8)
    for _ in range(120):
        x, y = int(rng.integers(20, 300)), int(rng.integers(20, 236))
        base[y - 4:y + 4, x - 4:x + 4] = int(rng.integers(80, 240))
    # Reference shifted by (+14, -8) relative to moving
    import cv2
    ref = cv2.warpAffine(base, np.float32([[1, 0, 14], [0, 1, -8]]), (320, 256))
    p_ref = tmp_path / "ref_T.png"
    p_mov = tmp_path / "mov_T.png"
    Image.fromarray(ref).save(p_ref)
    Image.fromarray(base).save(p_mov)
    res = align_thermal_translation(p_ref, p_mov, reference_image_id="r", moving_image_id="m")
    assert res["status"] == "REGISTERED"
    dx, dy = res["transform"][0][2], res["transform"][1][2]
    assert abs(dx - 14.0) < 1.0 and abs(dy + 8.0) < 1.0


def test_mpo_rjpeg_format_allowed_for_upload():
    import main
    assert "MPO" in main.ALLOWED_FORMATS and "JPEG" in main.ALLOWED_FORMATS

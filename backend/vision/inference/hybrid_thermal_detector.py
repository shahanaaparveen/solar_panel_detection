"""Hybrid radiometric (DJI Thermal SDK) + YOLO grayscale hotspot detector.

Outputs stay explicitly unvalidated (severity_status='UNVALIDATED').
"""
from __future__ import annotations

import logging
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from time import perf_counter
from typing import Any

import cv2
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from PIL import Image, ImageOps

from ..association.iou import box_iou
from ..config import get_hybrid_thermal_config
from ..models.model_registry import ModelLoadError, ModelUnavailable, registry
from ..schemas.detection import Detection
from .base_detector import infer, infer_array

_DEFAULT_BASE_INFER = infer

logger = logging.getLogger("solar_inspect.hybrid_thermal")


class SdkUnavailableError(RuntimeError):
    """Raised when the proprietary DJI Thermal SDK binary is absent or fails."""


def is_visible_filename(image_path: str | Path) -> bool:
    """Identify DJI visible-spectrum RGB frames by standard _V suffix."""
    stem = Path(image_path).stem.upper()
    return stem.endswith("_V") or stem.endswith("_RGB")


def is_thermal_filename(image_path: str | Path) -> bool:
    """Identify DJI thermal frames by standard _T suffix."""
    return Path(image_path).stem.upper().endswith("_T")


def resolve_dji_cli_path(sdk_dir: str | None = None) -> Path | None:
    """Resolve the DJI IRP CLI binary strictly from DJI_TSDK_DIR."""
    raw = (os.getenv("DJI_TSDK_DIR", "") if sdk_dir is None else sdk_dir).strip()
    if not raw:
        return None
    root = Path(raw)
    if root.is_file():
        return root
    if sys.platform.startswith("win"):
        candidate = root / "utility" / "bin" / "windows" / "release_x64" / "dji_irp.exe"
    else:
        candidate = root / "utility" / "bin" / "linux" / "release_x64" / "dji_irp"
    return candidate if candidate.is_file() else None


def extract_xmp_lrf_distance(image_path: Path) -> float | None:
    """Read optional DJI laser rangefinder distance (m) from XMP header."""
    try:
        chunk = Path(image_path).read_bytes()[:131072].decode("latin1", errors="ignore")
    except OSError:
        return None
    match = re.search(r'drone-dji:LRFTargetDistance="([^"]+)"', chunk)
    if not match:
        return None
    try:
        dist = float(match.group(1))
    except ValueError:
        return None
    return dist if 1.0 <= dist <= 300.0 else None


def extract_temperature_celsius(
    image_path: Path,
    *,
    sdk_dir: str | None = None,
    use_xmp_lrf_distance: bool = True,
    timeout_s: float = 20.0,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Invoke read-only DJI SDK CLI into a temp dir and return (512, 640) float32 Celsius array."""
    cli = resolve_dji_cli_path(sdk_dir)
    if cli is None:
        raise SdkUnavailableError("DJI_TSDK_DIR is unset or dji_irp CLI binary was not found.")

    src = Path(image_path)
    lrf_distance = extract_xmp_lrf_distance(src) if use_xmp_lrf_distance else None

    with tempfile.TemporaryDirectory(prefix="dji_irp_") as tmp:
        raw_out = Path(tmp) / f"{src.stem}_float32.raw"
        cmd = [
            str(cli),
            "-s", str(src),
            "-a", "measure",
            "-o", str(raw_out),
            "--measurefmt", "float32",
        ]
        if lrf_distance is not None:
            cmd.extend(["--distance", f"{lrf_distance:.3f}"])
        try:
            proc = subprocess.run(
                cmd,
                cwd=tmp,
                capture_output=True,
                text=True,
                timeout=timeout_s,
                check=False,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            raise SdkUnavailableError(f"DJI SDK CLI invocation failed: {exc}") from exc

        if proc.returncode != 0 or not raw_out.is_file():
            detail = (proc.stderr or proc.stdout or "").strip().splitlines()
            msg = detail[-1] if detail else f"exit code {proc.returncode}"
            raise SdkUnavailableError(f"DJI SDK CLI failed on {src.name}: {msg}")

        data = np.fromfile(raw_out, dtype="<f4")

    if data.size == 512 * 640:
        arr = data.reshape((512, 640)).astype(np.float32)
    else:
        raise SdkUnavailableError(
            f"Unexpected float32 output size from DJI SDK ({data.size} floats; expected {512 * 640})."
        )
    if not np.isfinite(arr).all():
        raise SdkUnavailableError("DJI SDK returned non-finite temperature pixels.")

    return arr, {
        "cli_name": cli.name,
        "distance_m": lrf_distance,
        "distance_source": "xmp_lrf" if lrf_distance is not None else "file_metadata",
    }


def _fill_small_holes(mask_u8: np.ndarray, max_hole_area: int = 4000) -> np.ndarray:
    inv = (1 - mask_u8).astype(np.uint8)
    num_l, labels, stats, _ = cv2.connectedComponentsWithStats(inv, connectivity=4)
    out = mask_u8.copy()
    h, w = mask_u8.shape
    for lbl in range(1, num_l):
        x, y, cw, ch, area = [int(v) for v in stats[lbl]]
        touches_border = x == 0 or y == 0 or (x + cw) >= w or (y + ch) >= h
        if not touches_border and area <= max_hole_area:
            out[labels == lbl] = 1
    return out


def build_refined_panel_mask(temp_c: np.ndarray, rough_thr_c: float = 0.10) -> tuple[np.ndarray, dict[str, Any]]:
    """Build texture+coolness refined PV panel mask directly from float32 Celsius array."""
    t_f32 = temp_c.astype(np.float32)
    h, w = t_f32.shape
    total_px = h * w
    sm = cv2.GaussianBlur(t_f32, (15, 15), 0)
    s_min, s_max = float(sm.min()), float(sm.max())
    if s_max - s_min < 1e-4:
        return np.zeros((h, w), dtype=np.uint8), {"coverage": 0.0, "cooler": False, "smoother": False}

    med5 = cv2.medianBlur(t_f32, 5)
    resid = np.abs(t_f32 - med5)
    resid_q = np.clip(resid * 100.0, 0, 255).astype(np.uint8)
    rough_med = cv2.medianBlur(resid_q, 7).astype(np.float32) / 100.0
    rough = cv2.GaussianBlur(rough_med, (9, 9), 0)

    scaled = np.clip((sm - s_min) / (s_max - s_min) * 255.0, 0, 255).astype(np.uint8)
    otsu_u8, _ = cv2.threshold(scaled, 0, 1, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    otsu_t = s_min + (otsu_u8 / 255.0) * (s_max - s_min)

    rough_bg = rough >= max(rough_thr_c * 1.4, float(np.percentile(rough, 65)))
    if float((rough >= rough_thr_c * 1.4).mean()) >= 0.05 and rough_bg.any():
        ground_med = float(np.median(sm[rough_bg]))
        cool_limit = min(max(otsu_t, ground_med - 0.15 * (ground_med - s_min)), ground_med - 0.8)
    else:
        cool_limit = otsu_t

    cand = ((rough <= rough_thr_c) & (sm <= cool_limit)).astype(np.uint8)
    cleaned = cv2.morphologyEx(cand, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7)))
    cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (11, 11)))

    min_comp_area = max(16, int(round(total_px * 0.008)))
    num_l, labels, stats, _ = cv2.connectedComponentsWithStats(cleaned, connectivity=8)
    kw = min(41, max(3, (w // 12) | 1))
    kh = min(25, max(3, (h // 16) | 1))
    k_notch = cv2.getStructuringElement(cv2.MORPH_RECT, (kw, kh))
    pad = max(4, min(24, max(kw, kh) // 2 + 2))

    merged = np.zeros((h, w), dtype=np.uint8)
    for lbl in range(1, num_l):
        if int(stats[lbl, cv2.CC_STAT_AREA]) < min_comp_area:
            continue
        comp_pad = np.pad((labels == lbl).astype(np.uint8), pad, mode="edge")
        closed_pad = cv2.morphologyEx(comp_pad, cv2.MORPH_CLOSE, k_notch)
        merged[closed_pad[pad:-pad, pad:-pad] == 1] = 1

    final_mask = _fill_small_holes(merged, max_hole_area=max(200, int(round(total_px * 0.012))))
    if final_mask.sum() > 0 and (1 - final_mask).sum() > 0:
        cooler = float(t_f32[final_mask == 1].mean()) < float(t_f32[final_mask == 0].mean())
        lap = np.abs(cv2.Laplacian(t_f32, cv2.CV_32F, ksize=3))
        smoother = float(lap[final_mask == 1].mean()) < float(lap[final_mask == 0].mean())
    else:
        cooler = final_mask.sum() > 0
        smoother = final_mask.sum() > 0

    return final_mask, {
        "coverage": round(float(final_mask.mean()) * 100.0, 2),
        "cooler": cooler,
        "smoother": smoother,
    }


def masked_median_delta(
    temp_c: np.ndarray,
    mask: np.ndarray,
    kernel: int = 31,
    *,
    min_delta_c: float | None = None,
    approx_tol_c: float = 1.5,
) -> np.ndarray:
    """Compute exact pixel - local k x k median delta inside mask on temperature grid.

    When `min_delta_c` is provided, uses reflect-padded uint8 `cv2.medianBlur` as a
    fast conservative lower-bound screen and evaluates exact float32 `np.partition`
    for every in-mask pixel near or above `min_delta_c` (bit-exact on candidates).
    """
    t_f32 = temp_c.astype(np.float32)
    h, w = t_f32.shape
    ys, xs = np.where(mask == 1)
    if len(ys) == 0:
        return np.zeros((h, w), dtype=np.float32)
    k = max(3, int(kernel) | 1)
    pad = k // 2

    if min_delta_c is not None and len(ys) > 4096 and k >= 9:
        t_lo = float(np.percentile(t_f32[ys, xs], 1)) - 2.0
        t_hi = float(np.percentile(t_f32, 99.5)) + 2.0
        step = max(0.05, (t_hi - t_lo) / 250.0)
        scaled = np.clip(np.round((t_f32 - t_lo) / step), 0, 255).astype(np.uint8)
        scaled_pad = cv2.copyMakeBorder(scaled, pad, pad, pad, pad, borderType=cv2.BORDER_REFLECT_101)
        coarse_med_u8 = cv2.medianBlur(scaled_pad, k)[pad:-pad, pad:-pad]
        coarse_delta = t_f32 - (t_lo + coarse_med_u8.astype(np.float32) * step)
        tol = float(approx_tol_c) + 2.0 * step
        cys, cxs = np.where((mask == 1) & (coarse_delta >= (float(min_delta_c) - tol)))
        delta = np.zeros((h, w), dtype=np.float32)
        delta[ys, xs] = coarse_delta[ys, xs]
        target_ys, target_xs = cys, cxs
    else:
        delta = np.zeros((h, w), dtype=np.float32)
        target_ys, target_xs = ys, xs

    n_px = len(target_ys)
    if n_px > 0:
        padded = np.pad(t_f32, pad, mode="reflect")
        win = sliding_window_view(padded, (k, k))
        med_vals = np.empty(n_px, dtype=np.float32)
        mid = (k * k) // 2
        for start in range(0, n_px, 4096):
            end = min(n_px, start + 4096)
            patch = win[target_ys[start:end], target_xs[start:end]].reshape(end - start, -1)
            med_vals[start:end] = np.partition(patch, mid, axis=1)[:, mid]
        delta[target_ys, target_xs] = t_f32[target_ys, target_xs] - med_vals
    return delta


def classify_severity_band(delta_c: float, bands: tuple[tuple[float, str], ...]) -> str | None:
    """Assign unvalidated placeholder band from delta_C thresholds sorted high-to-low."""
    for threshold, label in sorted(bands, key=lambda pair: pair[0], reverse=True):
        if delta_c >= threshold:
            return label
    return None


def _to_grayscale_bgr(source_path: Path) -> np.ndarray:
    """Convert EXIF-oriented source thermal frame to BGR->GRAY->BGR ndarray."""
    with Image.open(source_path) as src:
        rgb = np.asarray(ImageOps.exif_transpose(src).convert("RGB"))
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)


def _write_grayscale_copy(source_path: Path, dst_path: Path) -> tuple[int, int]:
    """Convert EXIF-oriented source thermal frame to BGR->GRAY->BGR on disk without modifying source."""
    gray_bgr = _to_grayscale_bgr(source_path)
    cv2.imwrite(str(dst_path), gray_bgr)
    h, w = gray_bgr.shape[:2]
    return w, h


def _run_yolo_grayscale(image_path: Path, cfg: dict[str, Any]) -> tuple[list[dict], str, str | None]:
    """Run thermal YOLO detector on grayscale BGR->GRAY->BGR copy; avoids disk PNG write when unpatched."""
    imgsz = cfg.get("yolo_imgsz", 640)
    conf = cfg.get("yolo_conf", 0.20)
    use_gray = cfg.get("grayscale_yolo_input", True)
    if infer is _DEFAULT_BASE_INFER and use_gray:
        gray_bgr = _to_grayscale_bgr(image_path)
        detections, _ms, version = infer_array(
            "thermal_defect_detection",
            gray_bgr,
            "thermal",
            image_size=imgsz,
            confidence=conf,
        )
    else:
        with tempfile.TemporaryDirectory(prefix="solar_gray_") as tmp:
            gray_path = Path(tmp) / f"{image_path.stem}_gray.png"
            _write_grayscale_copy(image_path, gray_path)
            detections, _ms, version = infer(
                "thermal_defect_detection",
                gray_path if use_gray else image_path,
                "thermal",
                image_size=imgsz,
                confidence=conf,
            )
    sha = None
    try:
        sha = registry.get("thermal_defect_detection").get("sha256")
    except (ModelUnavailable, ModelLoadError):
        pass
    return detections, version, sha


def detect_hotspots_from_temperature(
    temp_c: np.ndarray,
    *,
    output_size: tuple[int, int] | None = None,
    yolo_detections: list[dict] | None = None,
    cfg: dict[str, Any] | None = None,
    model_version: str = "hybrid-radiometric-v1",
    model_sha256: str | None = None,
    inference_ms: float | None = None,
    mask_override: np.ndarray | None = None,
) -> tuple[list[dict], dict[str, Any]]:
    """Core testable radiometric hotspot pipeline from a float32 Celsius array."""
    settings = cfg or get_hybrid_thermal_config()
    h, w = temp_c.shape
    out_w, out_h = output_size if output_size is not None else (w, h)
    scale_x = out_w / float(w)
    scale_y = out_h / float(h)

    if mask_override is not None:
        mask = mask_override.astype(np.uint8)
        mask_info = {"coverage": round(float(mask.mean()) * 100.0, 2), "cooler": True, "smoother": True}
    else:
        mask, mask_info = build_refined_panel_mask(temp_c, rough_thr_c=settings["rough_thr_c"])

    min_delta = float(settings["delta_threshold_c"])
    unconfirmed_min_delta = float(settings.get("unconfirmed_delta_c", min_delta))
    delta = masked_median_delta(temp_c, mask, kernel=settings["bg_kernel"], min_delta_c=min_delta)
    min_area = int(settings["min_area_raw_px"])
    hot = ((mask == 1) & (delta >= min_delta)).astype(np.uint8)
    num_l, labels, stats, _ = cv2.connectedComponentsWithStats(hot, connectivity=8)

    candidates = []
    for lbl in range(1, num_l):
        rx, ry, rw, rh, area = [int(v) for v in stats[lbl]]
        if area < min_area:
            continue
        max_dc = float(delta[labels == lbl].max())
        x1 = float(rx) * scale_x
        y1 = float(ry) * scale_y
        x2 = float(rx + rw) * scale_x
        y2 = float(ry + rh) * scale_y
        candidates.append({
            "bbox": {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
            "delta_C": round(max_dc, 2),
            "area": float(area),
        })

    # Optional greedy 1-to-1 IoU confirmation against grayscale YOLO detections
    yolo_list = list(yolo_detections or [])
    confirm_iou = float(settings["confirm_iou"])
    pairs = []
    for ci, cand in enumerate(candidates):
        for yi, ydet in enumerate(yolo_list):
            ov = box_iou(cand["bbox"], ydet["bbox"])
            if ov >= confirm_iou:
                pairs.append((ov, ci, yi))
    pairs.sort(reverse=True)
    matched_y: dict[int, float] = {}
    used_y = set()
    for _ov, ci, yi in pairs:
        if ci not in matched_y and yi not in used_y:
            used_y.add(yi)
            matched_y[ci] = float(yolo_list[yi]["confidence"])

    bands = settings["severity_bands"]
    results = []
    for ci, cand in enumerate(candidates):
        mconf = matched_y.get(ci)
        # Dual-gate suppression: unconfirmed candidates must clear higher unconfirmed_delta_c
        # while YOLO-confirmed detections are kept down to delta_threshold_c.
        if mconf is None and cand["delta_C"] < unconfirmed_min_delta:
            continue
        bbox = cand["bbox"]
        band = classify_severity_band(cand["delta_C"], bands)
        # Heuristic unvalidated confidence scalar for schema compatibility
        proxy_conf = mconf if mconf is not None else min(0.99, round(cand["delta_C"] / 20.0, 4))
        src = "hybrid_confirmed" if mconf is not None else "radiometric_candidate"
        norm_bbox = {
            "x1": bbox["x1"] / out_w,
            "y1": bbox["y1"] / out_h,
            "x2": bbox["x2"] / out_w,
            "y2": bbox["y2"] / out_h,
        }
        results.append(
            Detection(
                class_id=0,
                class_name="hotspot",
                confidence=proxy_conf,
                bbox=bbox,
                modality="thermal",
                model_id="hybrid-thermal-hotspot-v1",
                image_size={"width": out_w, "height": out_h},
                normalized_bbox=norm_bbox,
                inference_ms=inference_ms,
                model_version=model_version,
                model_sha256=model_sha256,
                delta_C=cand["delta_C"],
                area=cand["area"],
                model_conf=round(mconf, 4) if mconf is not None else None,
                severity_band=band,
                severity_status="UNVALIDATED",
                detection_source=src,
            ).to_dict()
        )
    return results, mask_info


def detect_thermal_hybrid_with_meta(
    image_path: str | Path,
    **kwargs,
) -> tuple[list[dict], float, str, dict[str, Any]]:
    """Run hybrid radiometric + YOLO detector with explicit fallback and routing status."""
    started = perf_counter()
    path = Path(image_path)
    cfg = get_hybrid_thermal_config()

    if is_visible_filename(path):
        elapsed_ms = (perf_counter() - started) * 1000.0
        return [], elapsed_ms, "skipped_visible_frame", {
            "status": "SKIPPED_NON_THERMAL",
            "message": f"Skipped visible (*_V) file {path.name}; returning 0 thermal detections.",
            "radiometric_status": "SKIPPED_NON_THERMAL",
        }

    with Image.open(path) as img:
        orig_w, orig_h = ImageOps.exif_transpose(img).size

    try:
        temp_c, sdk_meta = extract_temperature_celsius(
            path,
            sdk_dir=kwargs.get("sdk_dir", cfg["sdk_dir"]),
            use_xmp_lrf_distance=cfg["use_xmp_lrf_distance"],
        )
    except SdkUnavailableError as exc:
        logger.warning("DJI Thermal SDK fallback for %s: %s", path.name, exc)
        # Do not crash on missing SDK or CLI failure: fall back to model-only grayscale inference
        yolo_dets, y_ver, y_sha = _run_yolo_grayscale(path, cfg)
        fallback_dets = []
        for det in yolo_dets:
            b = det["bbox"]
            bw_raw = max(0.0, (b["x2"] - b["x1"]) / max(1.0, orig_w / 640.0))
            bh_raw = max(0.0, (b["y2"] - b["y1"]) / max(1.0, orig_h / 512.0))
            fallback_dets.append({
                **det,
                "delta_C": None,
                "area": round(bw_raw * bh_raw, 1),
                "model_conf": round(float(det["confidence"]), 4),
                "severity_band": None,
                "severity_status": "UNVALIDATED",
                "detection_source": "yolo_grayscale_fallback",
            })
        elapsed_ms = (perf_counter() - started) * 1000.0
        return fallback_dets, elapsed_ms, y_ver, {
            "status": "COMPLETED",
            "message": f"SDK unavailable ({exc}); used grayscale YOLO fallback.",
            "radiometric_status": "FALLBACK_MODEL_ONLY",
            "model_sha256": y_sha,
        }

    yolo_dets: list[dict] = []
    yolo_ver = "hybrid-radiometric-only"
    yolo_sha = None
    yolo_warning = None
    if cfg["confirm_with_yolo"]:
        try:
            yolo_dets, yolo_ver, yolo_sha = _run_yolo_grayscale(path, cfg)
        except (ModelUnavailable, ModelLoadError) as exc:
            yolo_warning = f"YOLO confirmation skipped ({exc})"
            logger.warning("%s for %s", yolo_warning, path.name)

    detections, mask_info = detect_hotspots_from_temperature(
        temp_c,
        output_size=(orig_w, orig_h),
        yolo_detections=yolo_dets,
        cfg=cfg,
        model_version=f"hybrid+{yolo_ver}" if yolo_dets or cfg["confirm_with_yolo"] else "hybrid-radiometric-only",
        model_sha256=yolo_sha,
    )
    elapsed_ms = (perf_counter() - started) * 1000.0
    for d in detections:
        d["inference_ms"] = elapsed_ms

    return detections, elapsed_ms, f"hybrid+{yolo_ver}", {
        "status": "COMPLETED",
        "message": yolo_warning or "Hybrid radiometric + grayscale YOLO inference completed (UNVALIDATED).",
        "radiometric_status": "RADIOMETRIC_HYBRID",
        "sdk_meta": sdk_meta,
        "mask_info": mask_info,
        "model_sha256": yolo_sha,
    }


def detect_thermal_hybrid(image_path: str | Path, **kwargs) -> tuple[list[dict], float, str]:
    """3-tuple interface matching base_detector.infer."""
    detections, elapsed_ms, version, _meta = detect_thermal_hybrid_with_meta(image_path, **kwargs)
    return detections, elapsed_ms, version

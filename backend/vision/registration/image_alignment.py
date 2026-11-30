"""Evidence-gated RGB/thermal and same-modal image registration."""
from PIL import Image, ImageOps
from .calibration import apply_camera_calibration, resolution_scale_matrix
from .feature_extraction import extract_features
from .feature_matching import match_descriptors
from .homography import estimate_homography
from .metadata import extract_image_metadata
from .validation import validate_registration


def _compose_with_prescale(matrix, moving_shape, ref_shape):
    """Compose moving->scaled_moving->ref homography back to original moving pixel coordinates."""
    import numpy as np

    scale = np.asarray(resolution_scale_matrix(moving_shape, ref_shape), dtype=np.float64)
    return matrix @ scale


def align_images(
    reference_path,
    moving_path,
    minimum_matches=12,
    reference_image_id=None,
    moving_image_id=None,
    calibration=None,
    modality_hint="cross_modal",
):
    """Register moving_path into reference_path pixel coordinates when feature/calibration checks pass."""
    try:
        import cv2
        import numpy as np
    except ImportError:
        return {
            "status": "UNREGISTERED",
            "reason": "OpenCV is unavailable",
            "source_image_id": moving_image_id,
            "target_image_id": reference_image_id,
        }

    try:
        with Image.open(reference_path) as source:
            reference = np.asarray(ImageOps.exif_transpose(source).convert("L"))
        with Image.open(moving_path) as source:
            moving = np.asarray(ImageOps.exif_transpose(source).convert("L"))
    except (OSError, ValueError):
        return {
            "status": "UNREGISTERED",
            "reason": "An image could not be decoded",
            "source_image_id": moving_image_id,
            "target_image_id": reference_image_id,
        }

    if calibration and calibration.get("extrinsic_homography"):
        return {
            "status": "REGISTERED",
            "source_image_id": moving_image_id,
            "target_image_id": reference_image_id,
            "transform": calibration["extrinsic_homography"],
            "matches": None,
            "inliers": None,
            "inlier_ratio": 1.0,
            "quality": 1.0,
            "mean_reprojection_error_px": 0.0,
            "method": "Calibrated Extrinsic Parameters",
        }

    ref_cal, _ = apply_camera_calibration(
        reference,
        (calibration or {}).get("reference_camera_matrix"),
        (calibration or {}).get("reference_dist_coeffs"),
    )
    mov_cal, _ = apply_camera_calibration(
        moving,
        (calibration or {}).get("moving_camera_matrix"),
        (calibration or {}).get("moving_dist_coeffs"),
    )

    strategies = [("SIFT", "raw", False)]
    if modality_hint == "cross_modal":
        strategies.append(("SIFT", "clahe_edge", mov_cal.shape != ref_cal.shape))
        strategies.append(("AKAZE", "clahe_edge", mov_cal.shape != ref_cal.shape))

    best_failure = None
    for det_name, prep_mode, prescale in strategies:
        mov_input = (
            cv2.resize(mov_cal, (ref_cal.shape[1], ref_cal.shape[0]), interpolation=cv2.INTER_AREA)
            if prescale
            else mov_cal
        )
        kp1, des1, used_det = extract_features(ref_cal, detector_name=det_name, preprocess=prep_mode)
        kp2, des2, _ = extract_features(mov_input, detector_name=det_name, preprocess=prep_mode)
        if des1 is None or des2 is None:
            best_failure = best_failure or {
                "status": "UNREGISTERED",
                "reason": "Insufficient visual features",
            }
            continue

        good = match_descriptors(des1, des2, ratio=0.72, cross_check=(prep_mode != "raw"))
        if len(good) < minimum_matches:
            best_failure = best_failure or {
                "status": "UNREGISTERED",
                "reason": "Insufficient feature correspondences",
                "matches": len(good),
            }
            continue

        est = estimate_homography(kp1, kp2, good, ransac_threshold=4.0)
        if est["matrix"] is not None and prescale:
            est["matrix"] = _compose_with_prescale(est["matrix"], mov_cal.shape, ref_cal.shape)

        verdict = validate_registration(
            est,
            len(good),
            mov_cal.shape,
            minimum_matches=minimum_matches,
            min_inlier_ratio=0.5,
        )
        if verdict["valid"]:
            method_label = (
                "SIFT/AKAZE + RANSAC"
                if prep_mode == "raw"
                else f"{used_det} ({prep_mode}) + RANSAC"
            )
            return {
                "status": "REGISTERED",
                "source_image_id": moving_image_id,
                "target_image_id": reference_image_id,
                "transform": est["matrix"].tolist(),
                "matches": verdict["matches"],
                "inliers": verdict["inliers"],
                "inlier_ratio": verdict["quality"],
                "quality": verdict["quality"],
                "mean_reprojection_error_px": verdict["mean_reprojection_error_px"],
                "rmse_reprojection_error_px": verdict["rmse_reprojection_error_px"],
                "max_reprojection_error_px": verdict["max_reprojection_error_px"],
                "method": method_label,
                "metadata": {
                    "reference": extract_image_metadata(reference_path),
                    "moving": extract_image_metadata(moving_path),
                },
            }
        best_failure = {
            "status": "UNREGISTERED",
            "reason": verdict["reason"],
            "matches": verdict["matches"],
            "inliers": verdict["inliers"],
            "inlier_ratio": verdict["quality"],
            "quality": verdict["quality"],
        }

    result = best_failure or {"status": "UNREGISTERED", "reason": "Registration failed"}
    result.setdefault("source_image_id", moving_image_id)
    result.setdefault("target_image_id", reference_image_id)
    return result


def align_thermal_translation(
    reference_path,
    moving_path,
    *,
    reference_image_id=None,
    moving_image_id=None,
    min_response=0.25,
    min_ncc=0.45,
    min_overlap=0.15,
):
    """Evidence-gated consecutive thermal translation alignment via high-pass phase correlation.

    Maps coordinates from `moving_path` into `reference_path` pixel space cleanly when response,
    normalized cross-correlation, and overlap thresholds all pass.
    """
    try:
        import cv2
        import numpy as np
    except ImportError:
        return {
            "status": "UNREGISTERED",
            "reason": "OpenCV is unavailable",
            "source_image_id": moving_image_id,
            "target_image_id": reference_image_id,
        }

    try:
        with Image.open(reference_path) as src:
            ref_gray = np.asarray(ImageOps.exif_transpose(src).convert("L"), dtype=np.float32)
        with Image.open(moving_path) as src:
            mov_gray = np.asarray(ImageOps.exif_transpose(src).convert("L"), dtype=np.float32)
    except (OSError, ValueError):
        return {
            "status": "UNREGISTERED",
            "reason": "Thermal image could not be decoded",
            "source_image_id": moving_image_id,
            "target_image_id": reference_image_id,
        }

    if ref_gray.shape != mov_gray.shape or ref_gray.size == 0:
        return {
            "status": "UNREGISTERED",
            "reason": "Thermal frame shape mismatch",
            "source_image_id": moving_image_id,
            "target_image_id": reference_image_id,
        }

    orig_h, orig_w = ref_gray.shape[:2]
    work_w, work_h = (640, int(round(640 * orig_h / orig_w))) if orig_w > 640 else (orig_w, orig_h)
    scale_x = orig_w / float(work_w)
    scale_y = orig_h / float(work_h)

    ref_s = cv2.resize(ref_gray, (work_w, work_h), interpolation=cv2.INTER_AREA) if work_w != orig_w else ref_gray
    mov_s = cv2.resize(mov_gray, (work_w, work_h), interpolation=cv2.INTER_AREA) if work_w != orig_w else mov_gray

    hp_ref = ref_s - cv2.GaussianBlur(ref_s, (31, 31), 0)
    hp_mov = mov_s - cv2.GaussianBlur(mov_s, (31, 31), 0)
    hp_ref = hp_ref / (float(hp_ref.std()) + 1e-6)
    hp_mov = hp_mov / (float(hp_mov.std()) + 1e-6)

    hann = cv2.createHanningWindow((work_w, work_h), cv2.CV_32F)
    (dx, dy), response = cv2.phaseCorrelate(hp_mov, hp_ref, hann)
    mat_s = np.float32([[1.0, 0.0, dx], [0.0, 1.0, dy]])
    warped = cv2.warpAffine(hp_mov, mat_s, (work_w, work_h))
    valid_mask = cv2.warpAffine(np.ones((work_h, work_w), np.uint8), mat_s, (work_w, work_h), flags=cv2.INTER_NEAREST) > 0
    overlap = float(valid_mask.mean())
    ncc = -1.0
    if int(valid_mask.sum()) > 500:
        va, vb = warped[valid_mask], hp_ref[valid_mask]
        ncc = float(np.mean((va - va.mean()) * (vb - vb.mean())) / (va.std() * vb.std() + 1e-6))

    if response < min_response or ncc < min_ncc or overlap < min_overlap:
        return {
            "status": "UNREGISTERED",
            "reason": f"Phase correlation below gate (resp={response:.3f}, ncc={ncc:.3f}, ov={overlap:.2f})",
            "source_image_id": moving_image_id,
            "target_image_id": reference_image_id,
            "quality": round(float(max(0.0, min(1.0, response))), 4),
        }

    full_dx = float(dx * scale_x)
    full_dy = float(dy * scale_y)
    return {
        "status": "REGISTERED",
        "source_image_id": moving_image_id,
        "target_image_id": reference_image_id,
        "transform": [[1.0, 0.0, full_dx], [0.0, 1.0, full_dy], [0.0, 0.0, 1.0]],
        "quality": round(float(max(0.0, min(1.0, response))), 4),
        "ncc": round(ncc, 4),
        "overlap": round(overlap, 4),
        "mean_reprojection_error_px": 0.0,
        "method": "Thermal High-Pass Phase Correlation",
    }

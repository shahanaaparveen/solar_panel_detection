import hashlib
import json

import cv2
import numpy as np
from PIL import Image

from backend.training.inspect_pvis10k_near_duplicates import dhash, inspect, orb_metrics


def _textured_image(path, shift=0):
    rng = np.random.default_rng(41)
    image = rng.integers(0, 256, (256, 384), dtype=np.uint8)
    image = cv2.GaussianBlur(image, (3, 3), 0)
    if shift:
        transform = np.float32([[1, 0, shift], [0, 1, 0]])
        image = cv2.warpAffine(image, transform, (image.shape[1], image.shape[0]))
    assert cv2.imwrite(str(path), image)
    return image


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_dhash_and_orb_measure_related_frames(tmp_path):
    left_path, right_path = tmp_path / "left.png", tmp_path / "right.png"
    left = _textured_image(left_path)
    _textured_image(right_path, shift=2)

    assert isinstance(dhash(Image.fromarray(left)), int)
    metrics = orb_metrics(left_path, right_path, width=384)
    assert metrics["ratio_matches"] > 0
    assert metrics["homography_inliers"] > 0
    assert 0 <= metrics["inlier_fraction"] <= 1


def test_inspect_keeps_automated_candidate_unclassified(tmp_path):
    left_path, right_path = tmp_path / "left.png", tmp_path / "right.png"
    _textured_image(left_path)
    _textured_image(right_path, shift=2)
    base = {
        "station_id": "009", "image_id": 1, "file_name": "left.png",
        "path": str(left_path), "width": 384, "height": 256,
        "bytes": left_path.stat().st_size, "sha256": _sha(left_path),
        "phash64": "0000000000000000",
    }
    other = {**base, "image_id": 2, "file_name": "right.png", "path": str(right_path),
             "bytes": right_path.stat().st_size, "sha256": _sha(right_path)}
    audit = tmp_path / "audit.json"
    audit.write_text(json.dumps({"issue_count": 0,
                                 "phash_method": "unit-test hash",
                                 "near_duplicate_candidate_pairs": [
                                     {"left": base, "right": other, "hamming_distance": 2}]}),
                     encoding="utf-8")

    result = inspect(audit, tmp_path / "review.json", tmp_path / "sheets")

    assert result["candidate_count"] == 1
    assert result["candidates"][0]["human_classification"] == "REVIEW_PENDING"
    assert len(result["visual_contact_sheets"]) == 1

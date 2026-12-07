"""Measure and render conservative PVIS-10K near-duplicate candidates for review."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def dhash(image: Image.Image) -> int:
    gray = image.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
    values = np.asarray(gray, dtype=np.int16)
    bits = values[:, 1:] > values[:, :-1]
    value = 0
    for bit in bits.flat:
        value = (value << 1) | int(bit)
    return value


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def orb_metrics(left: Path, right: Path, width: int = 1200) -> dict[str, Any]:
    def load(path: Path):
        image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        if image is None:
            raise ValueError(f"OpenCV could not decode {path}")
        scale = min(1.0, width / image.shape[1])
        if scale < 1:
            image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        return image

    a, b = load(left), load(right)
    detector = cv2.ORB_create(nfeatures=3000, scaleFactor=1.2, nlevels=8)
    key_a, desc_a = detector.detectAndCompute(a, None)
    key_b, desc_b = detector.detectAndCompute(b, None)
    if desc_a is None or desc_b is None:
        return {"left_keypoints": len(key_a), "right_keypoints": len(key_b),
                "ratio_matches": 0, "homography_inliers": 0, "inlier_fraction": None}
    matches = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(desc_a, desc_b, k=2)
    good = [m for pair in matches if len(pair) == 2 for m, n in [pair] if m.distance < 0.75 * n.distance]
    inliers = 0
    if len(good) >= 4:
        pts_a = np.float32([key_a[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
        pts_b = np.float32([key_b[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
        _, mask = cv2.findHomography(pts_a, pts_b, cv2.RANSAC, 4.0)
        inliers = int(mask.sum()) if mask is not None else 0
    return {"left_keypoints": len(key_a), "right_keypoints": len(key_b),
            "ratio_matches": len(good), "homography_inliers": inliers,
            "inlier_fraction": round(inliers / len(good), 4) if good else None}


def _candidate_records(audit: dict[str, Any]) -> list[dict[str, Any]]:
    result = []
    for index, pair in enumerate(audit.get("near_duplicate_candidate_pairs", []), start=1):
        left, right = pair["left"], pair["right"]
        left_path, right_path = Path(left["path"]), Path(right["path"])
        if not left_path.is_file() or not right_path.is_file():
            raise FileNotFoundError(f"Candidate {index} has a missing source image")
        if sha256(left_path) != left["sha256"] or sha256(right_path) != right["sha256"]:
            raise ValueError(f"Candidate {index} image hash changed after audit")
        with Image.open(left_path) as im_left, Image.open(right_path) as im_right:
            im_left.load(); im_right.load()
            left_dhash, right_dhash = dhash(im_left), dhash(im_right)
        record = {
            "candidate_id": f"ND-{index:04d}",
            "left": left,
            "right": right,
            "phash_hamming": int(pair["hamming_distance"]),
            "dhash_hamming": (left_dhash ^ right_dhash).bit_count(),
            "orb": orb_metrics(left_path, right_path),
            "human_classification": "REVIEW_PENDING",
        }
        result.append(record)
    return result


def _contact_sheets(candidates: list[dict[str, Any]], output_dir: Path,
                    pairs_per_sheet: int = 3, thumb_width: int = 640) -> list[str]:
    font = ImageFont.load_default()
    files = []
    for start in range(0, len(candidates), pairs_per_sheet):
        batch = candidates[start:start + pairs_per_sheet]
        panels = []
        max_width, total_height = thumb_width * 2, 0
        for record in batch:
            labels = []
            thumbs = []
            for side in ("left", "right"):
                meta = record[side]
                path = Path(meta["path"])
                with Image.open(path) as source:
                    image = source.convert("RGB")
                    image.thumbnail((thumb_width, 500), Image.Resampling.LANCZOS)
                    thumbs.append(image.copy())
                labels.append(f"{meta['station_id']} | {meta['file_name']} | "
                              f"{meta['width']}x{meta['height']} | SHA256 {meta['sha256'][:12]}")
            height = max(image.height for image in thumbs) + 50
            row = Image.new("RGB", (max_width, height), "white")
            draw = ImageDraw.Draw(row)
            draw.text((4, 3), f"{record['candidate_id']} pHash={record['phash_hamming']} "
                      f"dHash={record['dhash_hamming']} ORB inliers="
                      f"{record['orb']['homography_inliers']}/{record['orb']['ratio_matches']}",
                      fill="black", font=font)
            y = 23
            for idx, thumb in enumerate(thumbs):
                x = idx * thumb_width
                row.paste(thumb, (x, y))
                draw.text((x + 3, height - 23), labels[idx], fill="black", font=font)
            panels.append(row)
            total_height += height
        sheet = Image.new("RGB", (max_width, total_height), "white")
        y = 0
        for panel in panels:
            sheet.paste(panel, (0, y)); y += panel.height
        path = output_dir / f"near_duplicate_candidates_{start + 1:02d}_{start + len(batch):02d}.jpg"
        if path.exists():
            raise FileExistsError(path)
        sheet.save(path, quality=92)
        files.append(str(path))
    return files


def inspect(audit_path: Path, output_path: Path, contact_dir: Path) -> dict[str, Any]:
    if output_path.exists():
        raise FileExistsError(output_path)
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    if audit.get("issue_count") != 0:
        raise ValueError("Image audit must be issue-free before near-duplicate review")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    contact_dir.mkdir(parents=True, exist_ok=True)
    candidates = _candidate_records(audit)
    sheets = _contact_sheets(candidates, contact_dir)
    report = {
        "source_image_audit": str(audit_path.resolve()),
        "candidate_count": len(candidates),
        "methods": [audit.get("phash_method"), "64-bit difference hash", "ORB local features + RANSAC homography"],
        "visual_contact_sheets": sheets,
        "classification_policy": "Automated metrics nominate candidates only; human review supplies classification.",
        "candidates": candidates,
    }
    output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--contact-dir", type=Path, required=True)
    args = parser.parse_args()
    result = inspect(args.audit, args.output, args.contact_dir)
    print(json.dumps({"candidate_count": result["candidate_count"],
                      "contact_sheets": result["visual_contact_sheets"],
                      "output": str(args.output.resolve())}, indent=2))


if __name__ == "__main__":
    main()

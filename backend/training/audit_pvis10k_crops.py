"""Verify polygon crop lineage and geometry against original station COCO."""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image
from pycocotools import mask as mask_utils
from shapely.affinity import translate
from shapely.geometry import Polygon, box
from shapely.ops import unary_union


def polygon_geometry(segmentation: object):
    if not isinstance(segmentation, list) or not segmentation:
        raise ValueError("Expected polygon segmentation list")
    polygons = []
    for ring in segmentation:
        values = np.asarray(ring, dtype=float)
        if values.size < 6 or values.size % 2 or not np.isfinite(values).all():
            raise ValueError("Malformed polygon coordinates")
        polygon = Polygon(values.reshape(-1, 2))
        if polygon.is_empty or polygon.area <= 0 or not polygon.is_valid:
            raise ValueError("Invalid polygon geometry")
        polygons.append(polygon)
    return unary_union(polygons)


def audit_crops(source_coco_path: Path, source_image_dir: Path,
                crop_coco_path: Path, crop_image_dir: Path,
                geometry_tolerance: float = 1e-6,
                progress_every: int = 5000) -> dict[str, Any]:
    source = json.loads(source_coco_path.read_text(encoding="utf-8-sig"))
    cropped = json.loads(crop_coco_path.read_text(encoding="utf-8-sig"))
    if progress_every < 0:
        raise ValueError("progress_every must be zero or greater")
    print(f"[audit] loaded {len(source.get('images', []))} source images, "
          f"{len(source.get('annotations', []))} source annotations, "
          f"{len(cropped.get('images', []))} crop images, "
          f"{len(cropped.get('annotations', []))} crop annotations", flush=True)
    source_images = {row["id"]: row for row in source["images"]}
    source_annotations = {row["id"]: row for row in source["annotations"]}
    if len(source_annotations) != len(source["annotations"]):
        raise ValueError("Duplicate source annotation IDs")
    categories = {row["id"] for row in source["categories"]}
    issues = []
    crop_categories = {row["id"] for row in cropped.get("categories", [])}
    if crop_categories != categories:
        issues.append({"issue": "crop_category_ids_mismatch",
                       "source_category_ids": sorted(categories),
                       "crop_category_ids": sorted(crop_categories)})
    crop_image_id_counts = Counter(row["id"] for row in cropped["images"])
    crop_annotation_id_counts = Counter(row["id"] for row in cropped["annotations"])
    crop_file_name_counts = Counter(Path(row["file_name"]).name for row in cropped["images"])
    for image_id, count in crop_image_id_counts.items():
        if count > 1:
            issues.append({"issue": "duplicate_crop_image_id", "patch_image_id": image_id,
                           "count": count})
    for annotation_id, count in crop_annotation_id_counts.items():
        if count > 1:
            issues.append({"issue": "duplicate_crop_annotation_id", "annotation_id": annotation_id,
                           "count": count})
    for file_name, count in crop_file_name_counts.items():
        if count > 1:
            issues.append({"issue": "duplicate_crop_file_name", "file_name": file_name,
                           "count": count})
    patch_rows = {row["id"]: row for row in cropped["images"]}
    emitted: Counter[int] = Counter()
    per_patch_annotations: Counter[int] = Counter()
    max_geometry_delta = 0.0
    raster_area_mismatches = 0
    raster_bbox_mismatches = 0
    alignment_mae = []
    alignment_p95 = []
    cached_source_id = object()
    cached_source_pixels = None

    for patch_index, patch in enumerate(cropped["images"], start=1):
        source_id = patch.get("source_image_id")
        original = source_images.get(source_id)
        if original is None:
            issues.append({"issue": "missing_source_image", "patch_image_id": patch["id"]})
            continue
        source_name = Path(patch.get("source_file_name", "")).name
        if source_name != Path(original["file_name"]).name:
            issues.append({"issue": "source_filename_mismatch", "patch_image_id": patch["id"]})
        xoff, yoff = int(patch.get("x_offset", -1)), int(patch.get("y_offset", -1))
        width, height = int(patch["width"]), int(patch["height"])
        if xoff < 0 or yoff < 0 or width <= 0 or height <= 0 or \
           xoff + width > int(original["width"]) or yoff + height > int(original["height"]):
            issues.append({"issue": "invalid_crop_window", "patch_image_id": patch["id"]})
            continue
        patch_image = crop_image_dir / Path(patch["file_name"]).name
        original_image_path = source_image_dir / Path(original["file_name"]).name
        if not patch_image.is_file():
            issues.append({"issue": "missing_patch_image", "patch_image_id": patch["id"]})
        else:
            try:
                with Image.open(patch_image) as decoded:
                    decoded.load()
                    if decoded.size != (width, height):
                        issues.append({"issue": "patch_dimensions_mismatch", "patch_image_id": patch["id"],
                                       "coco_size": [width, height], "decoded_size": list(decoded.size)})
                    if original_image_path.is_file():
                        # The upstream crop JSON groups tiles by source image.
                        # Decode each large source once instead of once per tile.
                        if source_id != cached_source_id:
                            with Image.open(original_image_path) as source_image:
                                source_image.load()
                                cached_source_pixels = np.asarray(source_image.convert("RGB"))
                            cached_source_id = source_id
                        expected_pixels = np.asarray(
                            cached_source_pixels[yoff:yoff + height, xoff:xoff + width],
                            dtype=np.int16,
                        )
                        actual_pixels = np.asarray(decoded.convert("RGB"), dtype=np.int16)
                        if actual_pixels.shape == expected_pixels.shape:
                            difference = np.abs(actual_pixels - expected_pixels)
                            alignment_mae.append(float(difference.mean()))
                            alignment_p95.append(float(np.percentile(difference, 95)))
                        else:
                            issues.append({"issue": "patch_pixel_shape_mismatch", "patch_image_id": patch["id"]})
                    else:
                        issues.append({"issue": "missing_source_image_file", "patch_image_id": patch["id"]})
            except Exception as exc:
                issues.append({"issue": "patch_decode_failed", "patch_image_id": patch["id"],
                               "error": f"{type(exc).__name__}: {exc}"})
        if progress_every and patch_index % progress_every == 0:
            print(f"[audit] crop files {patch_index}/{len(cropped['images'])}; "
                  f"issues={len(issues)}", flush=True)

    print(f"[audit] crop file verification complete; issues={len(issues)}; "
          "checking annotation lineage and raster geometry", flush=True)
    annotation_rows_per_patch = Counter(
        int(annotation["image_id"]) for annotation in cropped["annotations"]
    )
    for annotation_index, annotation in enumerate(cropped["annotations"], start=1):
        patch = patch_rows.get(annotation["image_id"])
        if patch is None:
            issues.append({"issue": "annotation_references_missing_patch", "annotation_id": annotation["id"]})
            continue
        source_id = annotation.get("source_annotation_id")
        original_ann = source_annotations.get(source_id)
        original_image = source_images.get(annotation.get("source_image_id"))
        if original_ann is None or original_image is None:
            issues.append({"issue": "missing_source_annotation_or_image", "annotation_id": annotation["id"]})
            continue
        if annotation.get("source_image_id") != patch.get("source_image_id") or \
           original_ann.get("image_id") != patch.get("source_image_id"):
            issues.append({"issue": "source_image_lineage_mismatch", "annotation_id": annotation["id"]})
        if annotation.get("category_id") not in categories or \
           annotation.get("category_id") != original_ann.get("category_id"):
            issues.append({"issue": "category_lineage_mismatch", "annotation_id": annotation["id"]})
        if int(annotation.get("iscrowd", 0)) != int(original_ann.get("iscrowd", 0)):
            issues.append({"issue": "iscrowd_lineage_mismatch", "annotation_id": annotation["id"]})
        try:
            xoff, yoff = float(patch["x_offset"]), float(patch["y_offset"])
            patch_width, patch_height = int(patch["width"]), int(patch["height"])
            original_geometry = polygon_geometry(original_ann["segmentation"])
            expected = translate(original_geometry.intersection(
                box(xoff, yoff, xoff + patch_width, yoff + patch_height)), -xoff, -yoff)
            actual = polygon_geometry(annotation["segmentation"])
            difference = float(expected.symmetric_difference(actual).area)
            max_geometry_delta = max(max_geometry_delta, difference)
            if difference > geometry_tolerance:
                issues.append({"issue": "polygon_clip_geometry_mismatch",
                               "annotation_id": annotation["id"],
                               "source_annotation_id": source_id,
                               "symmetric_difference_area": difference})
            bounds = actual.bounds
            if bounds[0] < -geometry_tolerance or bounds[1] < -geometry_tolerance or \
               bounds[2] > patch_width + geometry_tolerance or bounds[3] > patch_height + geometry_tolerance:
                issues.append({"issue": "polygon_outside_crop", "annotation_id": annotation["id"]})
            encoded = mask_utils.merge(mask_utils.frPyObjects(
                annotation["segmentation"], patch_height, patch_width))
            raster_area = float(mask_utils.area(encoded))
            raster_bbox = mask_utils.toBbox(encoded).astype(float).tolist()
            if raster_area <= 0 or raster_bbox[2] <= 0 or raster_bbox[3] <= 0:
                issues.append({"issue": "nonpositive_rasterized_instance", "annotation_id": annotation["id"]})
            if not math.isclose(float(annotation["area"]), raster_area, rel_tol=0, abs_tol=1e-6):
                raster_area_mismatches += 1
            if len(annotation.get("bbox", [])) != 4 or any(
                    not math.isclose(float(a), float(b), rel_tol=0, abs_tol=1e-6)
                    for a, b in zip(annotation["bbox"], raster_bbox)):
                raster_bbox_mismatches += 1
            emitted[int(source_id)] += 1
            per_patch_annotations[int(patch["id"])] += 1
        except Exception as exc:
            issues.append({"issue": "crop_annotation_audit_failed", "annotation_id": annotation.get("id"),
                           "source_annotation_id": source_id,
                           "error": f"{type(exc).__name__}: {exc}"})
        if progress_every and annotation_index % progress_every == 0:
            print(f"[audit] annotations {annotation_index}/{len(cropped['annotations'])}; "
                  f"issues={len(issues)}", flush=True)

    source_ids = set(source_annotations)
    omitted = sorted(source_ids - set(emitted))
    listed_crop_files = {Path(row["file_name"]).name for row in cropped["images"]}
    actual_crop_files = {path.name for path in crop_image_dir.iterdir() if path.is_file()}
    unlisted_crop_files = sorted(actual_crop_files - listed_crop_files)
    missing_crop_files = sorted(listed_crop_files - actual_crop_files)
    if unlisted_crop_files:
        issues.append({"issue": "unlisted_crop_image_files", "count": len(unlisted_crop_files),
                       "examples": unlisted_crop_files[:100]})
    if missing_crop_files:
        issues.append({"issue": "missing_crop_image_files", "count": len(missing_crop_files),
                       "examples": missing_crop_files[:100]})
    patch_count_mismatches = []
    for patch_id in patch_rows:
        checked_count = int(per_patch_annotations.get(patch_id, 0))
        row_count = int(annotation_rows_per_patch.get(patch_id, 0))
        if checked_count != row_count:
            patch_count_mismatches.append({
                "patch_image_id": int(patch_id),
                "expected_count": checked_count,
                "actual_count": row_count,
            })
    return {
        "source_coco": str(source_coco_path), "crop_coco": str(crop_coco_path),
        "source_images": len(source_images), "source_annotations": len(source_annotations),
        "crop_images": len(patch_rows), "crop_annotations": len(cropped["annotations"]),
        "duplicate_crop_image_id_count": sum(count > 1 for count in crop_image_id_counts.values()),
        "duplicate_crop_annotation_id_count": sum(count > 1 for count in crop_annotation_id_counts.values()),
        "duplicate_crop_file_name_count": sum(count > 1 for count in crop_file_name_counts.values()),
        "unlisted_crop_image_file_count": len(unlisted_crop_files),
        "missing_crop_image_file_count": len(missing_crop_files),
        "source_annotations_emitted_at_least_once": len(emitted),
        "source_annotations_with_no_retained_crop": omitted,
        "crop_replicates_by_source_annotation": dict(emitted),
        "patch_annotation_count_mismatches": len(patch_count_mismatches),
        "patch_annotation_count_mismatch_examples": patch_count_mismatches[:100],
        "max_polygon_symmetric_difference_area": max_geometry_delta,
        "jpeg_reencode_alignment": {
            "compared_patch_count": len(alignment_mae),
            "mean_absolute_channel_difference_mean": float(np.mean(alignment_mae)) if alignment_mae else None,
            "mean_absolute_channel_difference_max": float(np.max(alignment_mae)) if alignment_mae else None,
            "p95_absolute_channel_difference_mean": float(np.mean(alignment_p95)) if alignment_p95 else None,
        },
        "rasterized_area_mismatch_count": raster_area_mismatches,
        "rasterized_bbox_mismatch_count": raster_bbox_mismatches,
        "issue_count": len(issues), "issues": issues,
        "note": "Any source annotation with no retained crop must be reconciled to the official crop report's tiny/invalid/zero-window dispositions.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-coco", required=True, type=Path)
    parser.add_argument("--source-image-dir", required=True, type=Path)
    parser.add_argument("--crop-coco", required=True, type=Path)
    parser.add_argument("--crop-image-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--progress-every", type=int, default=5000,
                        help="Print an audit heartbeat every N images/annotations; zero disables progress output.")
    args = parser.parse_args()
    result = audit_crops(args.source_coco, args.source_image_dir,
                         args.crop_coco, args.crop_image_dir,
                         progress_every=args.progress_every)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(args.output.resolve()),
                      "source_annotations": result["source_annotations"],
                      "retained_source_annotations": result["source_annotations_emitted_at_least_once"],
                      "crop_annotations": result["crop_annotations"],
                      "issues": result["issue_count"],
                      "max_geometry_delta": result["max_polygon_symmetric_difference_area"]}, indent=2))


if __name__ == "__main__":
    main()

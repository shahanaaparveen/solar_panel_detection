"""Audit COCO polygon topology and published area/bboxes against rasterized masks."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import zipfile
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any

import numpy as np
from pycocotools import mask as mask_utils
from shapely.geometry import Polygon
from shapely.validation import explain_validity


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def audit_station(archive_path: Path, row: dict[str, str], *, sample_limit: int) -> dict[str, Any]:
    result = {"station_id": row["station_id"], "archive": archive_path.name,
              "publisher_sha256": row["sha256"].lower(), "computed_sha256": sha256(archive_path),
              "size_bytes": archive_path.stat().st_size, "zip_crc": None,
              "image_count": 0, "annotation_count": 0, "category_mapping": {},
              "duplicate_image_id_count": 0, "duplicate_annotation_id_count": 0,
              "missing_image_reference_count": 0, "category_reference_error_count": 0,
              "polygon_fragment_count": 0, "invalid_polygon_count": 0,
              "nonfinite_coordinate_count": 0, "out_of_image_coordinate_count": 0,
              "empty_mask_count": 0, "rasterized_area_mismatch_count": 0,
              "rasterized_bbox_mismatch_count": 0, "examples": []}
    if result["size_bytes"] != int(row["zip_bytes"]):
        raise ValueError(f"Publisher size mismatch for {archive_path.name}")
    if result["computed_sha256"] != row["sha256"].lower():
        raise ValueError(f"Publisher SHA-256 mismatch for {archive_path.name}")
    with zipfile.ZipFile(archive_path) as archive:
        bad = archive.testzip()
        result["zip_crc"] = "PASS" if bad is None else f"FAIL:{bad}"
        if bad is not None:
            raise ValueError(f"ZIP CRC failed for {archive_path.name}: {bad}")
        station = row["station_id"]
        coco_path = f"train/{station}/instances.json"
        coco = json.loads(archive.read(coco_path))
    images = coco.get("images", [])
    annotations = coco.get("annotations", [])
    categories = {int(item["id"]): item["name"] for item in coco.get("categories", [])}
    result["image_count"] = len(images)
    result["annotation_count"] = len(annotations)
    result["category_mapping"] = categories
    if len(images) != int(row["image_count"]) or len(annotations) != int(row["instance_count"]):
        raise ValueError(f"Publisher COCO counts mismatch for {archive_path.name}")
    image_by_id = {}
    for image in images:
        image_id = image.get("id")
        if image_id in image_by_id:
            result["duplicate_image_id_count"] += 1
        image_by_id[image_id] = image
    seen_annotation_ids = set()
    for annotation in annotations:
        ann_id = annotation.get("id")
        if ann_id in seen_annotation_ids:
            result["duplicate_annotation_id_count"] += 1
        seen_annotation_ids.add(ann_id)
        image = image_by_id.get(annotation.get("image_id"))
        if image is None:
            result["missing_image_reference_count"] += 1
            continue
        if annotation.get("category_id") not in categories:
            result["category_reference_error_count"] += 1
            continue
        width, height = int(image["width"]), int(image["height"])
        segmentation = annotation.get("segmentation")
        if not isinstance(segmentation, list) or not segmentation:
            result["invalid_polygon_count"] += 1
            continue
        valid_for_raster = True
        for ring in segmentation:
            result["polygon_fragment_count"] += 1
            if not isinstance(ring, list) or len(ring) < 6 or len(ring) % 2:
                result["invalid_polygon_count"] += 1
                valid_for_raster = False
                continue
            coordinates = np.asarray(ring, dtype=np.float64)
            if not np.isfinite(coordinates).all():
                result["nonfinite_coordinate_count"] += 1
                valid_for_raster = False
                continue
            points = coordinates.reshape(-1, 2)
            if np.any(points[:, 0] < 0) or np.any(points[:, 0] > width) or \
               np.any(points[:, 1] < 0) or np.any(points[:, 1] > height):
                result["out_of_image_coordinate_count"] += 1
            polygon = Polygon(points)
            if polygon.is_empty or polygon.area <= 0 or not polygon.is_valid:
                result["invalid_polygon_count"] += 1
                if len(result["examples"]) < sample_limit:
                    result["examples"].append({"annotation_id": ann_id,
                        "issue": "invalid_polygon_topology", "detail": explain_validity(polygon)})
                valid_for_raster = False
        if not valid_for_raster:
            continue
        try:
            encoded = mask_utils.frPyObjects(segmentation, height, width)
            rle = mask_utils.merge(encoded)
            raster_area = float(mask_utils.area(rle))
            raster_bbox = mask_utils.toBbox(rle).astype(float).tolist()
        except Exception as exc:
            result["invalid_polygon_count"] += 1
            if len(result["examples"]) < sample_limit:
                result["examples"].append({"annotation_id": ann_id,
                    "issue": "rasterization_failed", "detail": f"{type(exc).__name__}: {exc}"})
            continue
        if raster_area <= 0:
            result["empty_mask_count"] += 1
        if not math.isclose(float(annotation.get("area", float("nan"))), raster_area,
                            rel_tol=0, abs_tol=1e-6):
            result["rasterized_area_mismatch_count"] += 1
            if len(result["examples"]) < sample_limit:
                result["examples"].append({"annotation_id": ann_id, "issue": "rasterized_area_mismatch",
                    "published_area": annotation.get("area"), "rasterized_area": raster_area})
        published_bbox = annotation.get("bbox")
        if not isinstance(published_bbox, list) or len(published_bbox) != 4 or any(
                not math.isclose(float(a), float(b), rel_tol=0, abs_tol=1e-6)
                for a, b in zip(published_bbox, raster_bbox)):
            result["rasterized_bbox_mismatch_count"] += 1
            if len(result["examples"]) < sample_limit:
                result["examples"].append({"annotation_id": ann_id, "issue": "rasterized_bbox_mismatch",
                    "published_bbox": published_bbox, "rasterized_bbox": raster_bbox})
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publisher-manifest", required=True, type=Path)
    parser.add_argument("--archive-root", required=True, type=Path)
    parser.add_argument("--stations", nargs="+", required=True)
    parser.add_argument("--sample-limit", type=int, default=100)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    with args.publisher_manifest.open(newline="", encoding="utf-8-sig") as stream:
        rows = {row["station_id"]: row for row in csv.DictReader(stream)
                if row["split"] == "train"}
    unknown = set(args.stations) - set(rows)
    if unknown:
        parser.error(f"Stations outside official training split: {sorted(unknown)}")
    stations = [audit_station(args.archive_root / rows[station]["archive"], rows[station],
                              sample_limit=args.sample_limit)
                for station in args.stations]
    count_keys = ("duplicate_image_id_count", "duplicate_annotation_id_count",
                  "missing_image_reference_count", "category_reference_error_count",
                  "invalid_polygon_count", "nonfinite_coordinate_count",
                  "out_of_image_coordinate_count", "empty_mask_count",
                  "rasterized_area_mismatch_count", "rasterized_bbox_mismatch_count")
    report = {"dataset": "PVIS-10K v1.0.0", "split": "train",
              "validation_method": "COCO polygon rings are rasterized with pycocotools; published area and bbox compared to raster mask.",
              "station_count": len(stations), "image_count": sum(s["image_count"] for s in stations),
              "annotation_count": sum(s["annotation_count"] for s in stations),
              "counts": {key: sum(s[key] for s in stations) for key in count_keys},
              "stations": stations}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(args.output.resolve()), "stations": len(stations),
                      "images": report["image_count"], "annotations": report["annotation_count"],
                      "counts": report["counts"]}, indent=2))


if __name__ == "__main__":
    main()

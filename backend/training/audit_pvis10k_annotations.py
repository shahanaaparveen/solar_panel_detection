"""Audit PVIS-10K COCO instance annotations without changing source data.

The source ZIPs are treated as immutable. The report records publisher bbox
versus segmentation-envelope differences because the pilot YOLO converter
consumes bboxes and does not retain polygons.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def audit_archive(path: Path, expected_hash: str | None) -> dict[str, Any]:
    digest = sha256(path)
    if expected_hash and digest.lower() != expected_hash.lower():
        raise ValueError(f"Publisher SHA256 mismatch for {path.name}: {digest}")
    with zipfile.ZipFile(path) as archive:
        bad_member = archive.testzip()
        if bad_member:
            raise ValueError(f"ZIP CRC failure in {path.name}: {bad_member}")
        json_files = [name for name in archive.namelist() if name.endswith("/instances.json")]
        if len(json_files) != 1:
            raise ValueError(f"Expected one instances.json in {path.name}, found {len(json_files)}")
        data = json.loads(archive.read(json_files[0]))

    categories = {int(c["id"]): c["name"] for c in data.get("categories", [])}
    if set(categories.values()) != {"pv_panel"}:
        raise ValueError(f"Unexpected categories in {path.name}: {categories}")
    images = {int(image["id"]): image for image in data.get("images", [])}
    fragment_counts: Counter[int] = Counter()
    vertex_counts: Counter[int] = Counter()
    malformed = []
    outliers = []
    edges: list[float] = []
    annotations_per_image: Counter[int] = Counter()
    ids: set[int] = set()
    for ann in data.get("annotations", []):
        ann_id = int(ann["id"])
        if ann_id in ids:
            malformed.append({"annotation_id": ann_id, "error": "duplicate annotation id"})
        ids.add(ann_id)
        image_id = int(ann["image_id"])
        image = images.get(image_id)
        if image is None:
            malformed.append({"annotation_id": ann_id, "error": "unknown image_id"})
            continue
        annotations_per_image[image_id] += 1
        raw = ann.get("segmentation")
        bbox = ann.get("bbox")
        if not isinstance(raw, list) or not raw or not isinstance(bbox, list) or len(bbox) != 4:
            malformed.append({"annotation_id": ann_id, "error": "missing/invalid segmentation or bbox"})
            continue
        points: list[tuple[float, float]] = []
        valid_fragments = 0
        for polygon in raw:
            if not isinstance(polygon, list) or len(polygon) < 6 or len(polygon) % 2:
                malformed.append({"annotation_id": ann_id, "error": "invalid polygon coordinate list"})
                continue
            coords = [float(value) for value in polygon]
            if not all(math.isfinite(value) for value in coords):
                malformed.append({"annotation_id": ann_id, "error": "non-finite polygon coordinate"})
                continue
            fragment = list(zip(coords[::2], coords[1::2]))
            points.extend(fragment)
            valid_fragments += 1
            vertex_counts[len(fragment)] += 1
            width, height = float(image["width"]), float(image["height"])
            if any(x < -1 or y < -1 or x > width + 1 or y > height + 1 for x, y in fragment):
                malformed.append({"annotation_id": ann_id, "error": "polygon vertex outside image bounds"})
        fragment_counts[valid_fragments] += 1
        if not points:
            continue
        x, y, w, h = map(float, bbox)
        width, height = float(image["width"]), float(image["height"])
        if not all(math.isfinite(v) for v in (x, y, w, h)) or w <= 0 or h <= 0:
            malformed.append({"annotation_id": ann_id, "error": "invalid bbox values"})
            continue
        if x < 0 or y < 0 or x + w > width + 1 or y + h > height + 1:
            malformed.append({"annotation_id": ann_id, "error": "bbox outside image bounds"})
        poly_box = [min(p[0] for p in points), min(p[1] for p in points),
                    max(p[0] for p in points), max(p[1] for p in points)]
        box_edges = [x, y, x + w, y + h]
        delta = [abs(box_edges[i] - poly_box[i]) for i in range(4)]
        maximum = max(delta)
        edges.append(maximum)
        if maximum > 1.0 and len(outliers) < 100:
            outliers.append({"annotation_id": ann_id, "image_id": image_id,
                             "file_name": image["file_name"], "bbox_xywh": bbox,
                             "polygon_envelope_xyxy": poly_box,
                             "edge_delta_px": delta, "max_edge_delta_px": maximum,
                             "source_notes": ann.get("source_notes", [])})

    ordered = sorted(edges)
    def percentile(q: float) -> float | None:
        if not ordered:
            return None
        return ordered[min(len(ordered) - 1, math.ceil(q * len(ordered)) - 1)]

    return {
        "archive": path.name,
        "archive_sha256": digest,
        "image_count": len(images),
        "annotation_count": len(data.get("annotations", [])),
        "images_without_annotations": sum(1 for image_id in images if not annotations_per_image[image_id]),
        "categories": categories,
        "segmentation_fragment_count_distribution": dict(sorted(fragment_counts.items())),
        "polygon_vertex_count_distribution": dict(sorted(vertex_counts.items())),
        "bbox_polygon_envelope_max_edge_delta_px": {
            "median": percentile(0.50), "p95": percentile(0.95), "p99": percentile(0.99),
            "max": max(ordered) if ordered else None,
            "over_1px_count": sum(value > 1 for value in edges),
            "over_1px_fraction": sum(value > 1 for value in edges) / max(1, len(edges)),
        },
        "malformed_annotation_count": len(malformed),
        "malformed_examples": malformed[:100],
        "bbox_polygon_outlier_examples": outliers,
        "source_note": "A bbox/polygon envelope difference is reported for review, not treated as invalid automatically.",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, type=Path, help="Directory containing official ZIPs and archive_manifest.csv")
    parser.add_argument("--output", required=True, type=Path, help="New or replaceable report path outside the source archive directory")
    parser.add_argument("--archives", nargs="+", help="Optional exact archive filenames; defaults to all manifest rows")
    args = parser.parse_args()
    manifest_path = args.source / "archive_manifest.csv"
    with manifest_path.open(newline="", encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    if args.archives:
        selected = set(args.archives)
        rows = [row for row in rows if row["archive"] in selected]
        missing = selected - {row["archive"] for row in rows}
        if missing:
            raise SystemExit(f"Archives absent from publisher manifest: {sorted(missing)}")
    audits = []
    for row in rows:
        path = args.source / row["archive"]
        if not path.is_file():
            continue
        audits.append(audit_archive(path, row["sha256"]))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    report = {"dataset": "PVIS-10K v1.0.0", "doi": "10.5281/zenodo.23886365",
              "license": "CC BY 4.0", "publisher_manifest": str(manifest_path),
              "audited_archive_count": len(audits), "archives": audits}
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(args.output), "audited_archive_count": len(audits),
                      "archives": [{"archive": a["archive"], "images": a["image_count"],
                                    "annotations": a["annotation_count"],
                                    "malformed": a["malformed_annotation_count"],
                                    "bbox_polygon": a["bbox_polygon_envelope_max_edge_delta_px"]}
                                   for a in audits]}, indent=2))


if __name__ == "__main__":
    main()

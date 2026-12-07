"""Build a hash-verified JSONL crop manifest with station-level split lineage."""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

STATIONS = ("009", "010", "012", "016", "017", "018", "019", "020", "021", "029", "033", "034")
DEVELOPMENT_FIT = {"009", "018"}
DEVELOPMENT_VALIDATION = {"033"}
PREPROCESSING_VERSION = "pvis10k-official-crop-512-stride-448-v1"


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def development_split(station: str) -> str:
    if station in DEVELOPMENT_FIT:
        return "development_fit"
    if station in DEVELOPMENT_VALIDATION:
        return "development_validation"
    return "development_excluded"


def annotation_retention_status(source_annotation: dict[str, Any],
                                crop_image: dict[str, Any]) -> str:
    """Describe crop retention and whether the source bbox fits wholly in this tile."""
    bbox = source_annotation.get("bbox")
    if not isinstance(bbox, list) or len(bbox) != 4:
        return "retained_bbox_status_unavailable"
    x, y, width, height = (float(value) for value in bbox)
    left, top = float(crop_image["x_offset"]), float(crop_image["y_offset"])
    right, bottom = left + int(crop_image["width"]), top + int(crop_image["height"])
    if x >= left and y >= top and x + width <= right and y + height <= bottom:
        return "retained_bbox_within_crop"
    return "retained_bbox_crosses_crop_window"


def mask_area_bin(area: float) -> str:
    if area <= 32**2:
        return "small_le_32px_square"
    if area <= 96**2:
        return "medium_le_96px_square"
    return "large_gt_96px_square"


def build_manifest(source_root: Path, crop_root: Path, image_audit_path: Path,
                   split_manifest_path: Path, crop_audit_root: Path,
                   jsonl_path: Path) -> dict[str, Any]:
    image_audit = read_json(image_audit_path)
    source_hashes = {
        (row["station_id"], int(row["image_id"])): row["sha256"]
        for row in image_audit["images"]
    }
    split_sha256 = sha256_file(split_manifest_path)
    # Fail before creating any manifest output if an audit is missing or not clean.
    for station in STATIONS:
        audit_path = crop_audit_root / f"phase8_crop_geometry_audit_station_{station}.json"
        if not audit_path.is_file():
            raise FileNotFoundError(f"Missing independent crop audit for station {station}: {audit_path}")
        audit = read_json(audit_path)
        if audit.get("issue_count") != 0:
            raise ValueError(f"Station {station} crop audit is not passing: {audit.get('issue_count')} issues")
    station_stats: dict[str, dict[str, Any]] = {}
    filename_stations: dict[str, set[str]] = defaultdict(set)
    global_source_class_counts: Counter[str] = Counter()
    global_crop_class_counts: Counter[str] = Counter()
    global_source_mask_area_bins: Counter[str] = Counter()
    global_crop_mask_area_bins: Counter[str] = Counter()
    global_crop_count = global_annotation_rows = 0
    output_hash = hashlib.sha256()
    jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    if jsonl_path.exists():
        raise FileExistsError(f"Refusing to overwrite lineage manifest: {jsonl_path}")
    partial_path = jsonl_path.with_name(jsonl_path.name + ".partial")
    if partial_path.exists():
        raise FileExistsError(f"Refusing to overwrite partial lineage manifest: {partial_path}")

    with partial_path.open("x", encoding="utf-8", newline="\n") as output:
        for station in STATIONS:
            source_station = source_root / "train" / station
            crop_station = crop_root / "train-crop" / station
            source_coco_path = source_station / "instances.json"
            crop_coco_path = crop_station / "instances.json"
            if not source_coco_path.is_file() or not crop_coco_path.is_file():
                raise FileNotFoundError(f"Missing source or crop COCO for station {station}")
            crop_audit_path = crop_audit_root / f"phase8_crop_geometry_audit_station_{station}.json"
            if not crop_audit_path.is_file():
                raise FileNotFoundError(f"Missing independent crop audit for station {station}: {crop_audit_path}")
            crop_audit = read_json(crop_audit_path)
            if crop_audit.get("issue_count") != 0:
                raise ValueError(f"Station {station} crop audit is not passing: {crop_audit.get('issue_count')} issues")
            source_coco = read_json(source_coco_path)
            crop_coco = read_json(crop_coco_path)
            for audit_key, expected_path in (("source_coco", source_coco_path),
                                             ("crop_coco", crop_coco_path)):
                audited_path = crop_audit.get(audit_key)
                if audited_path is not None and Path(audited_path).resolve() != expected_path.resolve():
                    raise ValueError(f"Station {station} audit {audit_key} path does not match manifest input")
            if crop_audit.get("source_annotations") not in (None, len(source_coco["annotations"])):
                raise ValueError(f"Station {station} audit source annotation count does not match COCO")
            if crop_audit.get("crop_annotations") not in (None, len(crop_coco["annotations"])):
                raise ValueError(f"Station {station} audit crop annotation count does not match COCO")
            upstream_report_path = crop_station / "instances.report.json"
            if not upstream_report_path.is_file():
                raise FileNotFoundError(f"Missing upstream crop report for station {station}: {upstream_report_path}")
            upstream_report = read_json(upstream_report_path)
            source_coco_hash = sha256_file(source_coco_path)
            crop_coco_hash = sha256_file(crop_coco_path)
            source_images = {int(row["id"]): row for row in source_coco["images"]}
            source_annotations = {int(row["id"]): row for row in source_coco["annotations"]}
            if len(source_annotations) != len(source_coco["annotations"]):
                raise ValueError(f"Duplicate source annotation IDs in station {station}")
            anns_by_patch: dict[int, list[dict[str, Any]]] = defaultdict(list)
            for annotation in crop_coco["annotations"]:
                anns_by_patch[int(annotation["image_id"])].append(annotation)
            station_image_rows = 0
            station_annotation_rows = 0
            station_crop_image_bytes = 0
            station_source_class_counts = Counter(str(row["category_id"]) for row in source_coco["annotations"])
            station_source_mask_area_bins: Counter[str] = Counter()
            for source_annotation in source_coco["annotations"]:
                if source_annotation.get("area") is not None:
                    station_source_mask_area_bins[mask_area_bin(float(source_annotation["area"]))] += 1
            station_crop_class_counts: Counter[str] = Counter()
            station_crop_mask_area_bins: Counter[str] = Counter()
            crop_names = set()

            for crop in crop_coco["images"]:
                crop_id = int(crop["id"])
                source_id = int(crop["source_image_id"])
                source_image = source_images.get(source_id)
                if source_image is None:
                    raise ValueError(f"Station {station}, crop {crop_id}: unknown source image {source_id}")
                if Path(crop["source_file_name"]).name != Path(source_image["file_name"]).name:
                    raise ValueError(f"Station {station}, crop {crop_id}: source filename mismatch")
                source_hash = source_hashes.get((station, source_id))
                if not source_hash:
                    raise ValueError(f"No audited source SHA256 for {station}/{source_id}")
                crop_path = crop_station / "images" / Path(crop["file_name"]).name
                if not crop_path.is_file():
                    raise FileNotFoundError(crop_path)
                station_crop_image_bytes += crop_path.stat().st_size
                crop_filename = Path(crop["file_name"]).name
                crop_names.add(crop_filename)
                filename_stations[crop_filename].add(station)
                annotations = anns_by_patch.get(crop_id, [])
                annotation_lineage = []
                for annotation in sorted(annotations, key=lambda row: int(row["id"])):
                    source_annotation_id = annotation.get("source_annotation_id")
                    source_annotation = source_annotations.get(int(source_annotation_id)) \
                        if source_annotation_id is not None else None
                    if source_annotation is None:
                        raise ValueError(
                            f"Station {station}, crop annotation {annotation['id']}: "
                            f"unknown source annotation {source_annotation_id}")
                    if int(source_annotation.get("image_id", -1)) != source_id:
                        raise ValueError(
                            f"Station {station}, crop annotation {annotation['id']}: source image mismatch")
                    if int(source_annotation.get("category_id", -1)) != int(annotation["category_id"]):
                        raise ValueError(
                            f"Station {station}, crop annotation {annotation['id']}: category lineage mismatch")
                    annotation_lineage.append({
                        "crop_annotation_id": int(annotation["id"]),
                        "source_annotation_id": int(source_annotation_id),
                        "category_id": int(annotation["category_id"]),
                        "retention_status": annotation_retention_status(source_annotation, crop),
                        "source_geometry_ref": {
                            "source_coco_sha256": source_coco_hash,
                            "source_annotation_id": int(source_annotation_id),
                        },
                        "crop_geometry_ref": {
                            "crop_coco_sha256": crop_coco_hash,
                            "crop_annotation_id": int(annotation["id"]),
                        },
                    })
                    category_key = str(int(annotation["category_id"]))
                    station_crop_class_counts[category_key] += 1
                    if annotation.get("area") is not None:
                        station_crop_mask_area_bins[mask_area_bin(float(annotation["area"]))] += 1
                record = {
                    "schema_version": "pvis10k-crop-lineage-record-v2",
                    "station_id": station,
                    "development_split": development_split(station),
                    "official_final_split": "train_all_12",
                    "preprocessing_version": PREPROCESSING_VERSION,
                    "source_image": {
                        "id": source_id, "file_name": source_image["file_name"],
                        "width": int(source_image["width"]), "height": int(source_image["height"]),
                        "sha256": source_hash,
                        "source_coco_sha256": source_coco_hash,
                    },
                    "crop_image": {
                        "id": crop_id, "file_name": crop_filename,
                        "width": int(crop["width"]), "height": int(crop["height"]),
                        "sha256": sha256_file(crop_path),
                        "crop_coco_sha256": crop_coco_hash,
                    },
                    "crop_window_xywh": [int(crop["x_offset"]), int(crop["y_offset"]),
                                         int(crop["width"]), int(crop["height"])],
                    "crop_annotation_ids": sorted(int(annotation["id"]) for annotation in annotations),
                    "annotation_lineage": annotation_lineage,
                    "crop_coco": str(crop_coco_path),
                    "source_coco": str(source_coco_path),
                    "crop_audit": str(crop_audit_path),
                }
                encoded = (json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
                output.write(encoded.decode("utf-8"))
                output_hash.update(encoded)
                station_image_rows += 1
                station_annotation_rows += len(annotations)

            actual_files = {p.name for p in (crop_station / "images").iterdir() if p.is_file()}
            if actual_files != crop_names:
                raise ValueError(
                    f"Station {station} crop file mismatch: missing={len(crop_names-actual_files)}, "
                    f"unlisted={len(actual_files-crop_names)}")
            station_stats[station] = {
                "source_image_count": len(source_images),
                "source_annotation_count": len(source_coco["annotations"]),
                "crop_image_count": station_image_rows,
                "crop_annotation_count": station_annotation_rows,
                "empty_crop_count": int(upstream_report.get("counts", {}).get("empty_patches", 0)),
                "crop_image_bytes": station_crop_image_bytes,
                "crop_output_bytes": station_crop_image_bytes + crop_coco_path.stat().st_size +
                                     upstream_report_path.stat().st_size,
                "crop_audit_sha256": sha256_file(crop_audit_path),
                "upstream_crop_report_sha256": sha256_file(upstream_report_path),
                "upstream_crop_counts": upstream_report.get("counts", {}),
                "crop_coco_sha256": crop_coco_hash,
                "source_coco_sha256": source_coco_hash,
                "unique_source_annotations_emitted": len({
                    int(annotation["source_annotation_id"])
                    for annotation in crop_coco["annotations"]
                    if annotation.get("source_annotation_id") is not None
                }),
                "source_annotations_without_retained_crop": len(crop_audit.get(
                    "source_annotations_with_no_retained_crop", [])),
                "category_mapping": {str(row["id"]): row["name"] for row in source_coco.get("categories", [])},
                "source_annotation_class_counts": dict(station_source_class_counts),
                "crop_annotation_class_counts": dict(station_crop_class_counts),
                "source_mask_area_bins": dict(station_source_mask_area_bins),
                "crop_mask_area_bins": dict(station_crop_mask_area_bins),
                "development_split": development_split(station),
                "official_final_split": "train_all_12",
            }
            global_crop_count += station_image_rows
            global_annotation_rows += station_annotation_rows
            global_source_class_counts.update(station_source_class_counts)
            global_crop_class_counts.update(station_crop_class_counts)
            global_source_mask_area_bins.update(station_source_mask_area_bins)
            global_crop_mask_area_bins.update(station_crop_mask_area_bins)

    partial_path.rename(jsonl_path)

    collisions = {name: sorted(stations) for name, stations in filename_stations.items()
                  if len(stations) > 1}
    return {
        "manifest_version": "pvis10k-crop-lineage-v2",
        "dataset": "PVIS-10K", "dataset_version": "1.0.0",
        "hash_algorithm": "SHA-256", "official_code_revision": "dcc12f74240eedfca02ce928e36467e36540873a",
        "source_root": str(source_root), "crop_root": str(crop_root),
        "source_image_hash_report": str(image_audit_path),
        "crop_audit_root": str(crop_audit_root),
        "station_split_manifest": str(split_manifest_path),
        "station_split_manifest_sha256": split_sha256,
        "jsonl_manifest": str(jsonl_path), "jsonl_sha256": output_hash.hexdigest(),
        "station_count": len(station_stats), "crop_image_count": global_crop_count,
        "crop_annotation_count": global_annotation_rows,
        "source_annotation_class_counts": dict(global_source_class_counts),
        "crop_annotation_class_counts": dict(global_crop_class_counts),
        "source_mask_area_bins": dict(global_source_mask_area_bins),
        "crop_mask_area_bins": dict(global_crop_mask_area_bins),
        "global_filename_collision_count": len(collisions),
        "global_filename_collision_examples": dict(list(collisions.items())[:100]),
        "development_fit_stations": sorted(DEVELOPMENT_FIT),
        "development_validation_stations": sorted(DEVELOPMENT_VALIDATION),
        "development_excluded_stations": sorted(set(STATIONS) - DEVELOPMENT_FIT - DEVELOPMENT_VALIDATION),
        "official_final_train_stations": list(STATIONS),
        "stations": station_stats,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--crop-root", required=True, type=Path)
    parser.add_argument("--image-audit", required=True, type=Path)
    parser.add_argument("--crop-audit-root", required=True, type=Path)
    parser.add_argument("--split-manifest", required=True, type=Path)
    parser.add_argument("--jsonl", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()
    if args.report.exists():
        raise FileExistsError(f"Refusing to overwrite manifest summary: {args.report}")
    report = build_manifest(args.source_root, args.crop_root, args.image_audit,
                            args.split_manifest, args.crop_audit_root, args.jsonl)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({key: report[key] for key in (
        "jsonl_manifest", "jsonl_sha256", "station_count", "crop_image_count",
        "crop_annotation_count", "global_filename_collision_count")}, indent=2))


if __name__ == "__main__":
    main()

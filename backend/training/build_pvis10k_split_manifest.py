"""Build an external, image-level manifest for the fixed PVIS-10K dev split."""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

DATASET_VERSION = "1.0.0"
CODE_REVISION = "dcc12f74240eedfca02ce928e36467e36540873a"
SPLIT_VERSION = "pvis10k-v1-station-holdout-v1"
TRAIN_STATIONS = ("009", "010", "012", "016", "017", "018", "019", "020", "021", "029", "033", "034")
FIT_STATIONS = frozenset(("009", "018"))
VALIDATION_STATIONS = frozenset(("033",))
SEALED_TEST_STATIONS = ("004", "005", "006", "013", "022", "028", "030", "031", "032")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def assignment(station: str) -> str:
    if station in FIT_STATIONS:
        return "development_fit"
    if station in VALIDATION_STATIONS:
        return "development_validation"
    return "development_excluded"


def build_manifest(source_root: Path, output_jsonl: Path, summary_path: Path) -> dict[str, Any]:
    if output_jsonl.exists() or summary_path.exists():
        raise FileExistsError("Refusing to overwrite an existing split manifest or summary")
    source_root = source_root.resolve()
    output_jsonl.parent.mkdir(parents=True, exist_ok=True)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, Any]] = []
    source_hashes: dict[str, str] = {}
    image_counts: Counter[str] = Counter()
    annotation_counts: Counter[str] = Counter()

    for station in TRAIN_STATIONS:
        station_root = source_root / station
        coco_path = station_root / "instances.json"
        data = json.loads(coco_path.read_text(encoding="utf-8-sig"))
        image_rows = data.get("images", [])
        annotations_by_image = Counter(row["image_id"] for row in data.get("annotations", []))
        image_ids = [row["id"] for row in image_rows]
        if len(set(image_ids)) != len(image_ids):
            raise ValueError(f"Duplicate image IDs in training station {station}")
        source_hashes[station] = sha256_file(coco_path)
        for image in image_rows:
            file_name = Path(image["file_name"]).name
            if not (station_root / "images" / file_name).is_file():
                raise FileNotFoundError(f"Missing training image: {station}/{file_name}")
            count = int(annotations_by_image.get(image["id"], 0))
            split_assignment = assignment(station)
            records.append({
                "split_version": SPLIT_VERSION,
                "dataset_version": DATASET_VERSION,
                "official_code_revision": CODE_REVISION,
                "source_station": station,
                "source_image_id": image["id"],
                "source_file_name": file_name,
                "width": int(image["width"]),
                "height": int(image["height"]),
                "source_annotation_count": count,
                "development_assignment": split_assignment,
                "final_twelve_station_fit_member": True,
                "source_station_coco_sha256": source_hashes[station],
            })
            image_counts[split_assignment] += 1
            annotation_counts[split_assignment] += count

    # Write via new paths only. This file does not enumerate or read test data.
    with output_jsonl.open("x", encoding="utf-8", newline="\n") as stream:
        for record in records:
            stream.write(json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n")
    summary = {
        "split_version": SPLIT_VERSION,
        "dataset_version": DATASET_VERSION,
        "official_code_revision": CODE_REVISION,
        "source_root": str(source_root),
        "source_station_coco_sha256": source_hashes,
        "fit_stations": sorted(FIT_STATIONS),
        "validation_stations": sorted(VALIDATION_STATIONS),
        "development_excluded_stations": [s for s in TRAIN_STATIONS if assignment(s) == "development_excluded"],
        "sealed_official_test_stations": list(SEALED_TEST_STATIONS),
        "split_unit": "source station; all crops and derivative augmentations inherit source assignment",
        "record_count": len(records),
        "image_counts_by_assignment": dict(image_counts),
        "annotation_counts_by_assignment": dict(annotation_counts),
        "final_fit_stations": list(TRAIN_STATIONS),
        "jsonl_sha256": sha256_file(output_jsonl),
    }
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True,
                        help="PVIS-10K train directory containing the 12 official station folders")
    parser.add_argument("--jsonl", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build_manifest(args.source_root, args.jsonl, args.summary), indent=2))


if __name__ == "__main__":
    main()

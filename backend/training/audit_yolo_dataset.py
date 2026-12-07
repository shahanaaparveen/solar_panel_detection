"""Decode and validate a prepared YOLO dataset plus station split manifest."""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True, type=Path, help="Prepared dataset root containing images/ and labels/")
    parser.add_argument("--split-manifest", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root, manifest_path = args.data.resolve(), args.split_manifest.resolve()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not manifest.get("dataset_version"):
        raise SystemExit("Dataset version is missing")
    groups, rows_by_split = {}, {}
    for split in ("train", "val", "test"):
        rows = manifest.get("splits", {}).get(split, [])
        if not rows:
            raise SystemExit(f"Empty manifest split: {split}")
        groups[split] = {str(row["group_id"]) for row in rows}
        rows_by_split[split] = rows
    for left, right in (("train", "val"), ("train", "test"), ("val", "test")):
        overlap = groups[left] & groups[right]
        if overlap:
            raise SystemExit(f"Group leakage across {left}/{right}: {sorted(overlap)}")

    errors, modes, dimensions, hashes, boxes = [], Counter(), Counter(), defaultdict(list), Counter()
    total_images = 0
    for split, rows in rows_by_split.items():
        seen = set()
        for row in rows:
            image = root / "images" / split / Path(row["image"]).name
            if image in seen:
                errors.append(f"Repeated image in {split}: {image.name}")
            seen.add(image)
            label = root / "labels" / split / f"{image.stem}.txt"
            if not image.is_file() or not label.is_file():
                errors.append(f"Missing pair in {split}: {image.name}")
                continue
            try:
                with Image.open(image) as im:
                    im.verify()
                with Image.open(image) as im:
                    im.load()
                    modes[im.mode] += 1
                    dimensions[f"{im.width}x{im.height}"] += 1
            except Exception as exc:
                errors.append(f"Image decode failure {image}: {exc}")
                continue
            hashes[sha256(image)].append({"split": split, "image": image.name,
                                          "group_id": str(row["group_id"])})
            total_images += 1
            for line_number, line in enumerate(label.read_text(encoding="utf-8").splitlines(), 1):
                parts = line.split()
                if len(parts) != 5:
                    errors.append(f"Malformed label {label}:{line_number}")
                    continue
                try:
                    cls, cx, cy, width, height = int(parts[0]), *map(float, parts[1:])
                except ValueError:
                    errors.append(f"Non-numeric label {label}:{line_number}")
                    continue
                if cls != 0 or not all(0 <= value <= 1 for value in (cx, cy, width, height)) or width <= 0 or height <= 0 or cx - width/2 < -1e-6 or cy - height/2 < -1e-6 or cx + width/2 > 1+1e-6 or cy + height/2 > 1+1e-6:
                    errors.append(f"Out-of-range class/box {label}:{line_number}")
                boxes[split] += 1
    duplicate_groups = [entries for entries in hashes.values() if len(entries) > 1]
    cross_split_duplicates = [entries for entries in duplicate_groups if len({e["split"] for e in entries}) > 1]
    if cross_split_duplicates:
        errors.append(f"Exact duplicate images cross splits: {cross_split_duplicates[:3]}")
    report = {"dataset_version": manifest["dataset_version"], "image_count_decoded": total_images,
              "modes": dict(modes), "dimensions": dict(dimensions), "box_count_by_split": dict(boxes),
              "exact_duplicate_hash_groups": len(duplicate_groups),
              "cross_split_duplicate_hash_groups": len(cross_split_duplicates),
              "group_count_by_split": {split: len(value) for split, value in groups.items()},
              "errors": errors, "passed": not errors}
    target = (args.output or root / "audit_report.json").resolve()
    target.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

"""Prepare a small, station-disjoint PVIS-10K YOLO detection subset.

The source archives and prepared data are intentionally kept outside the Git
checkout. COCO bounding boxes are retained as published; polygons are not
reinterpreted as additional labels.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import zipfile
from pathlib import Path


SUBSETS = {
    "train": ("PVDataset_train_009.zip", "PVDataset_train_018.zip"),
    "val": ("PVDataset_train_033.zip",),
    "test": ("PVDataset_test_024.zip",),
}
FULL_TRAIN_SUBSETS = {
    "train": (
        "PVDataset_train_009.zip", "PVDataset_train_010.zip", "PVDataset_train_012.zip",
        "PVDataset_train_016.zip", "PVDataset_train_017.zip", "PVDataset_train_018.zip",
        "PVDataset_train_019.zip", "PVDataset_train_020.zip", "PVDataset_train_021.zip",
        "PVDataset_train_029.zip", "PVDataset_train_034.zip",
    ),
    "val": ("PVDataset_train_033.zip",),
    "test": ("PVDataset_test_024.zip",),
}
ROLE = {"train": "model fitting", "val": "held-out tuning (source train partition)",
        "test": "publisher test partition; within-city station holdout"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def expected_hashes(manifest: Path) -> dict[str, str]:
    result = {}
    for row in manifest.read_text(encoding="utf-8").splitlines():
        fields = row.split()
        if len(fields) >= 2:
            result[fields[1]] = fields[0].lower()
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, type=Path, help="PVIS-10K source download directory")
    parser.add_argument("--output", required=True, type=Path, help="New prepared dataset directory outside the repository")
    parser.add_argument("--all-train-stations", action="store_true",
                        help="Include all 11 non-validation official training stations (keeps 033 as val and 9 final test sites sealed)")
    args = parser.parse_args()
    subsets = FULL_TRAIN_SUBSETS if args.all_train_stations else SUBSETS
    source, output = args.source.resolve(), args.output.resolve()
    if output.exists() and any(output.iterdir()):
        raise SystemExit(f"Output exists and is not empty: {output}")
    output.mkdir(parents=True, exist_ok=True)
    hashes = expected_hashes(source / "SHA256SUMS.txt")
    provenance = []
    summary = {"dataset": "PVIS-10K v1.0.0", "doi": "10.5281/zenodo.23886365",
               "license": "CC BY 4.0", "class_mapping": {"pv_panel": 0},
               "bbox_source": "publisher COCO bbox [x,y,width,height] in pixels",
               "splits": {}, "archives": {}}

    for split, archives in subsets.items():
        image_dir = output / "images" / split
        label_dir = output / "labels" / split
        image_dir.mkdir(parents=True, exist_ok=True)
        label_dir.mkdir(parents=True, exist_ok=True)
        split_images = split_boxes = 0
        split_groups = set()
        for archive_name in archives:
            archive = source / archive_name
            if not archive.is_file():
                raise SystemExit(f"Missing source archive: {archive}")
            actual = sha256(archive)
            expected = hashes.get(archive_name)
            if not expected or actual != expected:
                raise SystemExit(f"Publisher SHA256 mismatch for {archive_name}: {actual} != {expected}")
            with zipfile.ZipFile(archive) as zf:
                corrupt = zf.testzip()
                if corrupt:
                    raise SystemExit(f"Corrupt ZIP member {corrupt} in {archive_name}")
                json_members = [i for i in zf.namelist() if i.endswith("/instances.json")]
                if len(json_members) != 1:
                    raise SystemExit(f"Expected one instances.json in {archive_name}, found {json_members}")
                coco = json.loads(zf.read(json_members[0]))
                categories = {c["id"]: c["name"] for c in coco.get("categories", [])}
                if set(categories.values()) != {"pv_panel"}:
                    raise SystemExit(f"Unexpected category mapping: {categories}")
                image_rows = {row["id"]: row for row in coco.get("images", [])}
                grouped: dict[int, list[dict]] = {image_id: [] for image_id in image_rows}
                for ann in coco.get("annotations", []):
                    if ann.get("category_id") not in categories:
                        raise SystemExit(f"Unknown category ID in {archive_name}: {ann}")
                    image_id = ann["image_id"]
                    if image_id not in grouped:
                        raise SystemExit(f"Annotation references absent image {image_id}")
                    x, y, width, height = map(float, ann["bbox"])
                    iw, ih = float(image_rows[image_id]["width"]), float(image_rows[image_id]["height"])
                    if width <= 0 or height <= 0 or x < 0 or y < 0 or x + width > iw + 1 or y + height > ih + 1:
                        raise SystemExit(f"Invalid box {ann['bbox']} for {image_rows[image_id]['file_name']}")
                    grouped[image_id].append(ann)
                archive_images = 0
                archive_boxes = 0
                for image_id, row in image_rows.items():
                    source_path = row["file_name"]
                    json_parent = json_members[0].rsplit("/", 1)[0]
                    member = source_path if source_path in zf.namelist() else f"{json_parent}/images/{source_path}"
                    if member not in zf.namelist():
                        raise SystemExit(f"COCO image missing from archive: {source_path}")
                    filename = Path(source_path).name
                    destination = image_dir / filename
                    label_path = label_dir / f"{Path(filename).stem}.txt"
                    if destination.exists() or label_path.exists():
                        raise SystemExit(f"Image basename collision: {filename}")
                    with zf.open(member) as src, destination.open("wb") as dst:
                        shutil.copyfileobj(src, dst)
                    labels = []
                    for ann in grouped[image_id]:
                        x, y, width, height = map(float, ann["bbox"])
                        iw, ih = float(row["width"]), float(row["height"])
                        cx, cy = (x + width / 2) / iw, (y + height / 2) / ih
                        labels.append(f"0 {cx:.8f} {cy:.8f} {width / iw:.8f} {height / ih:.8f}")
                    label_path.write_text("\n".join(labels) + ("\n" if labels else ""), encoding="utf-8")
                    split_images += 1
                    archive_images += 1
                    split_boxes += len(labels)
                    archive_boxes += len(labels)
                    provenance.append({"image": str(destination), "group_id": Path(archive_name).stem,
                                       "split": split, "source_archive": archive_name,
                                       "source_image": source_path, "source_category": "pv_panel",
                                       "box_count": len(labels)})
                split_groups.add(Path(archive_name).stem)
                summary["archives"][archive_name] = {"sha256": actual, "images": archive_images,
                                                      "annotations": archive_boxes,
                                                      "source_split": "test" if "_test_" in archive_name else "train"}
        summary["splits"][split] = {"images": split_images, "boxes": split_boxes,
                                    "groups": sorted(split_groups), "role": ROLE[split]}

    data_yaml = output / "data.yaml"
    data_yaml.write_text("path: " + output.as_posix() + "\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n  0: pv_panel\n", encoding="utf-8")
    (output / "split_manifest.json").write_text(json.dumps({"dataset_version": "PVIS-10K-1.0.0-site-subset",
        "splits": {name: [{"image": r["image"], "group_id": r["group_id"]} for r in provenance if r["split"] == name]
                   for name in ("train", "val", "test")}}, indent=2), encoding="utf-8")
    training_sites = sorted({r["group_id"][-3:] for r in provenance if r["split"] == "train"})
    for split, evaluation_name in (("val", "validation"), ("test", "test")):
        eval_rows = [r for r in provenance if r["split"] == split]
        evaluation_sites = sorted({r["group_id"][-3:] for r in eval_rows})
        eval_manifest = {"dataset_version": "PVIS-10K-1.0.0-site-subset", "split": evaluation_name,
            "class_names": ["pv_panel"], "training_site_ids": training_sites,
            "evaluation_site_ids": evaluation_sites,
            "image_to_site": {Path(r["image"]).name: r["group_id"][-3:] for r in eval_rows}}
        (output / f"evaluation_{split}_manifest.json").write_text(
            json.dumps(eval_manifest, indent=2), encoding="utf-8")
    with (output / "provenance.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(provenance[0]))
        writer.writeheader()
        writer.writerows(provenance)
    (output / "preparation_report.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

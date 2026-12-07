"""Decode/hash official PVIS-10K training images and flag perceptual duplicates."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def perceptual_hash(image: Image.Image, size: int = 32, low_freq: int = 8) -> int:
    """64-bit low-frequency DCT hash from a grayscale thumbnail."""
    pixels = np.asarray(image.convert("L").resize((size, size), Image.Resampling.LANCZOS),
                        dtype=np.float64)
    positions = np.arange(size, dtype=np.float64)
    frequencies = positions[:, None]
    basis = np.cos(np.pi * (2 * positions + 1) * frequencies / (2 * size))
    basis[0] *= 1 / math.sqrt(2)
    basis *= math.sqrt(2 / size)
    transformed = basis @ pixels @ basis.T
    low = transformed[:low_freq, :low_freq].copy()
    threshold = float(np.median(low))
    bits = (low >= threshold).flatten()
    value = 0
    for bit in bits:
        value = (value << 1) | int(bit)
    return value


def hamming(left: int, right: int) -> int:
    return (left ^ right).bit_count()


class BKTree:
    """Small metric tree for finding perceptual hashes within a distance."""
    def __init__(self) -> None:
        self.root: tuple[int, list[int], dict[int, Any]] | None = None

    def add(self, value: int, index: int) -> None:
        if self.root is None:
            self.root = (value, [index], {})
            return
        node = self.root
        while True:
            distance = hamming(value, node[0])
            if distance == 0:
                node[1].append(index)
                return
            child = node[2].get(distance)
            if child is None:
                node[2][distance] = (value, [index], {})
                return
            node = child

    def query(self, value: int, radius: int) -> list[tuple[int, int]]:
        if self.root is None:
            return []
        matches = []
        pending = [self.root]
        while pending:
            node = pending.pop()
            distance = hamming(value, node[0])
            if distance <= radius:
                matches.extend((index, distance) for index in node[1])
            pending.extend(child for edge, child in node[2].items()
                           if distance - radius <= edge <= distance + radius)
        return matches


def audit(data_root: Path, stations: list[str], near_distance: int) -> dict[str, Any]:
    records = []
    issues = []
    per_station = {}
    for station in stations:
        station_root = data_root / "train" / station
        coco_path = station_root / "instances.json"
        image_root = station_root / "images"
        coco = json.loads(coco_path.read_text(encoding="utf-8-sig"))
        image_ids = set()
        names = set()
        station_rows = []
        for image_row in coco.get("images", []):
            image_id = image_row.get("id")
            name = Path(image_row.get("file_name", "")).name
            if image_id in image_ids:
                issues.append({"station": station, "image_id": image_id, "issue": "duplicate_image_id"})
            if name.casefold() in names:
                issues.append({"station": station, "file_name": name, "issue": "duplicate_image_filename"})
            image_ids.add(image_id)
            names.add(name.casefold())
            path = image_root / name
            if not path.is_file():
                issues.append({"station": station, "image_id": image_id, "file_name": name,
                               "issue": "missing_image_file"})
                continue
            try:
                with Image.open(path) as image:
                    image.load()
                    actual_size = list(image.size)
                    if actual_size != [image_row.get("width"), image_row.get("height")]:
                        issues.append({"station": station, "image_id": image_id, "file_name": name,
                                       "issue": "coco_dimensions_mismatch", "coco_size": [image_row.get("width"), image_row.get("height")],
                                       "decoded_size": actual_size})
                    phash = perceptual_hash(image)
                record = {"station_id": station, "image_id": image_id, "file_name": name,
                          "path": str(path), "width": actual_size[0], "height": actual_size[1],
                          "bytes": path.stat().st_size, "sha256": sha256(path), "phash64": f"{phash:016x}"}
                records.append(record)
                station_rows.append(record)
            except Exception as exc:
                issues.append({"station": station, "image_id": image_id, "file_name": name,
                               "issue": "image_decode_failed", "error": f"{type(exc).__name__}: {exc}"})
        per_station[station] = {"coco_images": len(coco.get("images", [])),
                                "decoded_images": len(station_rows),
                                "instance_annotations": len(coco.get("annotations", []))}

    hashes: dict[str, list[int]] = defaultdict(list)
    for index, row in enumerate(records):
        hashes[row["sha256"]].append(index)
    exact_groups = [[records[index] for index in indexes]
                    for indexes in hashes.values() if len(indexes) > 1]

    tree = BKTree()
    near_pairs = []
    for index, row in enumerate(records):
        value = int(row["phash64"], 16)
        for prior_index, distance in tree.query(value, near_distance):
            if records[prior_index]["sha256"] != row["sha256"]:
                near_pairs.append({"left": records[prior_index], "right": row,
                                   "hamming_distance": distance,
                                   "review_required": True})
        tree.add(value, index)

    return {
        "dataset": "PVIS-10K v1.0.0",
        "scope": "official train split only; no test images read",
        "stations": stations,
        "phash_method": "64-bit DCT low-frequency grayscale hash; 32x32 resized thumbnail",
        "near_duplicate_hamming_threshold": near_distance,
        "near_duplicate_note": "Pairs are candidates for human review, not declared duplicate labels.",
        "per_station": per_station,
        "image_count": len(records),
        "exact_duplicate_group_count": len(exact_groups),
        "exact_duplicate_groups": exact_groups,
        "near_duplicate_candidate_pair_count": len(near_pairs),
        "near_duplicate_candidate_pairs": near_pairs,
        "issue_count": len(issues),
        "issues": issues,
        "images": records,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", required=True, type=Path)
    parser.add_argument("--stations", nargs="+", required=True)
    parser.add_argument("--near-distance", type=int, default=4)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = audit(args.data_root, args.stations, args.near_distance)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(args.output.resolve()), "images": report["image_count"],
                      "issues": report["issue_count"],
                      "exact_duplicate_groups": report["exact_duplicate_group_count"],
                      "near_duplicate_candidate_pairs": report["near_duplicate_candidate_pair_count"]}, indent=2))


if __name__ == "__main__":
    main()

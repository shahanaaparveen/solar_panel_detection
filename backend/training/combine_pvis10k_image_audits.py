"""Combine disjoint training-station image audits and check cross-batch duplicates."""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

try:
    from .audit_pvis10k_images import BKTree
except ImportError:  # direct `python path/to/script.py` execution
    from audit_pvis10k_images import BKTree


def combine(paths: list[Path], near_distance: int) -> dict[str, Any]:
    reports = [json.loads(path.read_text(encoding="utf-8")) for path in paths]
    seen_stations: set[str] = set()
    records = []
    issues = []
    per_station = {}
    for report in reports:
        overlap = seen_stations & set(report["stations"])
        if overlap:
            raise ValueError(f"Duplicate station audit inputs: {sorted(overlap)}")
        seen_stations.update(report["stations"])
        records.extend(report["images"])
        issues.extend(report["issues"])
        per_station.update(report["per_station"])
    exact = defaultdict(list)
    for record in records:
        exact[record["sha256"]].append(record)
    exact_groups = [group for group in exact.values() if len(group) > 1]
    tree = BKTree()
    near_pairs = []
    for index, record in enumerate(records):
        value = int(record["phash64"], 16)
        for prior, distance in tree.query(value, near_distance):
            if records[prior]["sha256"] != record["sha256"]:
                near_pairs.append({"left": records[prior], "right": record,
                                   "hamming_distance": distance, "review_required": True})
        tree.add(value, index)
    return {
        "dataset": "PVIS-10K v1.0.0",
        "scope": "official train split only; no test images read",
        "stations": sorted(seen_stations),
        "input_reports": [str(path.resolve()) for path in paths],
        "phash_method": reports[0]["phash_method"],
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
    parser.add_argument("--inputs", nargs="+", required=True, type=Path)
    parser.add_argument("--near-distance", type=int, default=4)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = combine(args.inputs, args.near_distance)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(args.output.resolve()), "stations": len(report["stations"]),
                      "images": report["image_count"], "issues": report["issue_count"],
                      "exact_duplicate_groups": report["exact_duplicate_group_count"],
                      "near_duplicate_candidate_pairs": report["near_duplicate_candidate_pair_count"]}, indent=2))


if __name__ == "__main__":
    main()

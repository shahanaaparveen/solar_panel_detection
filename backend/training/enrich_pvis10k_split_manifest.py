"""Join a frozen station split to independently computed source-image hashes."""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

EXPECTED_STATIONS = {"009", "010", "012", "016", "017", "018", "019", "020", "021", "029", "033", "034"}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def enrich(split_jsonl: Path, image_audit_path: Path, output_jsonl: Path,
           summary_path: Path, expected_count: int = 5266,
           expected_stations: set[str] | None = None) -> dict[str, Any]:
    if output_jsonl.exists() or summary_path.exists():
        raise FileExistsError("Refusing to overwrite an existing hash-enriched manifest")
    split_rows = load_jsonl(split_jsonl)
    image_audit = json.loads(image_audit_path.read_text(encoding="utf-8"))
    if image_audit.get("issue_count") != 0:
        raise ValueError("Source-image audit has issues; refusing to freeze hashes")
    audit_rows = image_audit.get("images", [])
    audit_index = {}
    for row in audit_rows:
        key = (str(row["station_id"]), str(row["image_id"]), row["file_name"])
        if key in audit_index:
            raise ValueError(f"Duplicate source image in audit report: {key}")
        audit_index[key] = row
    split_index = {}
    for row in split_rows:
        key = (str(row["source_station"]), str(row["source_image_id"]), row["source_file_name"])
        if key in split_index:
            raise ValueError(f"Duplicate source image in split manifest: {key}")
        split_index[key] = row
    if set(audit_index) != set(split_index):
        raise ValueError(f"Split/audit image inventories differ: split={len(split_index)}, audit={len(audit_index)}, "
                         f"missing_audit={len(set(split_index)-set(audit_index))}, "
                         f"extra_audit={len(set(audit_index)-set(split_index))}")
    stations = {key[0] for key in split_index}
    required_stations = EXPECTED_STATIONS if expected_stations is None else expected_stations
    if stations != required_stations:
        raise ValueError(f"Expected stations {sorted(required_stations)}, got {sorted(stations)}")
    if len(split_rows) != expected_count or len(audit_rows) != expected_count:
        raise ValueError(f"Expected exactly {expected_count} source images; "
                         f"split={len(split_rows)}, audit={len(audit_rows)}")

    method = image_audit["phash_method"]
    rows = []
    assignment_counts: Counter[str] = Counter()
    annotation_counts: Counter[str] = Counter()
    station_counts: Counter[str] = Counter()
    for key in sorted(split_index, key=lambda item: (item[0], int(item[1]))):
        base = dict(split_index[key])
        audited = audit_index[key]
        source_path = Path(audited["path"])
        if not source_path.is_file():
            raise FileNotFoundError(source_path)
        if source_path.stat().st_size != int(audited["bytes"]):
            raise ValueError(f"Image size changed since audit: {source_path}")
        base.update({
            "source_path": str(source_path.resolve()),
            "source_bytes": int(audited["bytes"]),
            "sha256": str(audited["sha256"]).lower(),
            "phash64": str(audited["phash64"]).lower(),
            "phash_method": method,
        })
        rows.append(base)
        assignment_counts[base["development_assignment"]] += 1
        annotation_counts[base["development_assignment"]] += int(base["source_annotation_count"])
        station_counts[str(base["source_station"])] += 1

    output_jsonl.parent.mkdir(parents=True, exist_ok=True)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_hash = hashlib.sha256()
    with output_jsonl.open("x", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            encoded = (json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
            stream.write(encoded.decode("utf-8"))
            manifest_hash.update(encoded)
    summary = {
        "manifest_version": "pvis10k-v1-station-holdout-v2-hashed",
        "base_split_jsonl": str(split_jsonl.resolve()),
        "base_split_jsonl_sha256": sha256_file(split_jsonl),
        "source_image_audit": str(image_audit_path.resolve()),
        "source_image_audit_sha256": sha256_file(image_audit_path),
        "jsonl_manifest": str(output_jsonl.resolve()),
        "jsonl_sha256": manifest_hash.hexdigest(),
        "record_count": len(rows),
        "station_image_counts": dict(station_counts),
        "image_counts_by_assignment": dict(assignment_counts),
        "annotation_counts_by_assignment": dict(annotation_counts),
        "source_stations": sorted(stations),
        "held_out_test_stations_included": [],
        "hash_algorithm": "SHA-256",
        "perceptual_hash": method,
    }
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split-jsonl", type=Path, required=True)
    parser.add_argument("--image-audit", type=Path, required=True)
    parser.add_argument("--jsonl", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(enrich(args.split_jsonl, args.image_audit, args.jsonl, args.summary), indent=2))


if __name__ == "__main__":
    main()

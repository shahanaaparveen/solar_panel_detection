"""Inspect a resumable PVIS-10K station download without mutating it."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import zipfile
from pathlib import Path
from typing import Any


PART_RE = re.compile(r"^(\d{12})-(\d{12})\.part$")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def inspect_archive(row: dict[str, str], root: Path, chunk_size: int, *, verify_archives: bool = True) -> dict[str, Any]:
    station = row["station_id"]
    expected_bytes = int(row["zip_bytes"])
    expected_sha = row["sha256"].lower()
    archive_path = root / "archives" / row["archive"]
    part_dir = root / "archives" / station
    parts: dict[int, tuple[int, int, int]] = {}
    invalid_parts = []
    if part_dir.exists():
        for path in part_dir.glob("*.part"):
            match = PART_RE.match(path.name)
            if not match:
                invalid_parts.append({"file": path.name, "size": path.stat().st_size})
                continue
            start, end = int(match.group(1)), int(match.group(2))
            parts[start] = (end, path.stat().st_size, path.stat().st_size)

    ranges = []
    completed_bytes = 0
    missing_ranges = []
    for start in range(0, expected_bytes, chunk_size):
        end = min(start + chunk_size, expected_bytes) - 1
        row_part = parts.get(start)
        complete = bool(row_part and row_part[0] == end and row_part[1] == end - start + 1)
        record = {"start": start, "end": end, "bytes": end - start + 1,
                  "status": "COMPLETE" if complete else "MISSING_OR_INCOMPLETE"}
        ranges.append(record)
        if complete:
            completed_bytes += end - start + 1
        else:
            missing_ranges.append([start, end])

    archive_result: dict[str, Any] = {
        "path": str(archive_path), "exists": archive_path.is_file(),
        "expected_bytes": expected_bytes, "expected_sha256": expected_sha,
        "observed_bytes": archive_path.stat().st_size if archive_path.is_file() else None,
        "observed_sha256": None, "sha256_matches": False,
        "zip_crc_status": "NOT_CHECKED", "zip_file_count": None,
        "image_count": None, "annotation_count": None,
        "station_identity_matches": None, "image_annotation_references_match": None,
    }
    if verify_archives and archive_path.is_file():
        actual_sha = _sha256(archive_path)
        archive_result["observed_sha256"] = actual_sha
        archive_result["sha256_matches"] = (
            archive_path.stat().st_size == expected_bytes and actual_sha.lower() == expected_sha
        )
        if archive_result["sha256_matches"]:
            with zipfile.ZipFile(archive_path) as archive:
                bad = archive.testzip()
                archive_result["zip_crc_status"] = "PASS" if bad is None else f"FAIL:{bad}"
                archive_result["zip_file_count"] = len(archive.namelist())
                json_files = [name for name in archive.namelist() if name.endswith("/instances.json")]
                if len(json_files) == 1 and bad is None:
                    coco = json.loads(archive.read(json_files[0]))
                    archive_result["image_count"] = len(coco.get("images", []))
                    archive_result["annotation_count"] = len(coco.get("annotations", []))
                    archive_result["station_identity_matches"] = row["archive"].endswith(f"_{station}.zip")
                    image_basenames = {Path(image["file_name"]).name for image in coco.get("images", [])}
                    zip_basenames = {Path(name).name for name in archive.namelist()
                                     if name.lower().endswith((".jpg", ".jpeg"))}
                    archive_result["image_annotation_references_match"] = image_basenames <= zip_basenames

    extracted = root / "test" / station
    extracted_files = list(extracted.rglob("*")) if verify_archives and extracted.exists() else []
    extracted_json = [path for path in extracted_files if path.name == "instances.json"]
    extracted_images = [path for path in extracted_files if path.suffix.lower() in {".jpg", ".jpeg"}]
    extracted_result = {
        "root": str(extracted), "exists": extracted.exists(),
        "file_count": sum(path.is_file() for path in extracted_files) if verify_archives else None,
        "instances_json_count": len(extracted_json) if verify_archives else None,
        "jpeg_count": len(extracted_images) if verify_archives else None,
        "counts_match_publisher": (
            len(extracted_images) == int(row["image_count"])
            and sum(path.is_file() for path in extracted_files) == int(row["file_count"])
        ) if verify_archives and extracted.exists() else None,
    }
    complete_ranges = sum(item["status"] == "COMPLETE" for item in ranges)
    if archive_result["sha256_matches"]:
        current_state = "SHA256_VERIFIED"
    elif archive_path.is_file() and archive_path.stat().st_size == expected_bytes:
        current_state = "DOWNLOAD_COMPLETE"
    else:
        current_state = "DOWNLOAD_IN_PROGRESS"
    if archive_result["zip_crc_status"] == "PASS":
        current_state = "ARCHIVE_VALID"
    if archive_result["image_annotation_references_match"] is True and archive_result["station_identity_matches"] is True:
        current_state = "CONTENT_VERIFIED"
    if extracted_result["counts_match_publisher"] is True:
        current_state = "EXTRACTION_COMPLETE"
    return {
        "station_id": station, "split": row["split"], "city": row["city"],
        "evaluation_role": row["evaluation_role"],
        "publisher_image_count": int(row["image_count"]),
        "publisher_instance_count": int(row["instance_count"]),
        "publisher_file_count": int(row["file_count"]),
        "publisher_archive_bytes": expected_bytes, "publisher_sha256": expected_sha,
        "completed_range_count": complete_ranges,
        "incomplete_range_count": len(ranges) - complete_ranges,
        "expected_range_count": len(ranges), "completed_range_bytes": completed_bytes,
        "missing_ranges": missing_ranges, "invalid_part_files": invalid_parts,
        "range_integrity_note": "A chunk's URL range and length were checked by the downloader; the full archive SHA256 is the integrity authority.",
        "retry_state": "UNRECORDED_BY_CURRENT_DOWNLOADER",
        "archive_state": current_state, "ranges": ranges, "archive_verification": archive_result,
        "extraction_verification": extracted_result,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--publisher-manifest", required=True, type=Path)
    parser.add_argument("--download-root", required=True, type=Path)
    parser.add_argument("--chunk-size", type=int, default=64 * 1024 * 1024)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--ranges-only", action="store_true",
                        help="Skip full archive SHA/ZIP and extracted-file verification for a fast transfer snapshot.")
    args = parser.parse_args()
    if args.chunk_size <= 0:
        raise SystemExit("--chunk-size must be positive")
    with args.publisher_manifest.open(newline="", encoding="utf-8-sig") as stream:
        rows = [row for row in csv.DictReader(stream)
                if row["split"] == "test" and row["station_id"] != "024"]
    stations = [inspect_archive(row, args.download_root, args.chunk_size,
                                 verify_archives=not args.ranges_only) for row in rows]
    report = {
        "dataset": "PVIS-10K v1.0.0", "doi": "10.5281/zenodo.23886365",
        "policy": "Station 024 is diagnostic only; this report covers the untouched official test stations.",
        "chunk_size_bytes": args.chunk_size, "station_count": len(stations),
        "verification_mode": ("RANGES_ONLY_NO_ARCHIVE_OR_EXTRACTION_HASH_CHECK" if args.ranges_only
                              else "FULL_ARCHIVE_AND_EXTRACTION_CHECKS"),
        "verified_archive_count": sum(
            item["archive_verification"]["sha256_matches"]
            and item["archive_verification"]["zip_crc_status"] == "PASS"
            for item in stations),
        "total_completed_range_bytes": sum(item["completed_range_bytes"] for item in stations),
        "stations": stations,
    }
    serialized = json.dumps(report, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(serialized, encoding="utf-8")
    print(json.dumps({"station_count": report["station_count"],
                      "verified_archive_count": report["verified_archive_count"],
                      "completed_range_bytes": report["total_completed_range_bytes"],
                      "stations": [{"station": item["station_id"],
                                    "ranges": f"{item['completed_range_count']}/{item['expected_range_count']}",
                                    "verified": item["archive_verification"]["sha256_matches"]
                                               and item["archive_verification"]["zip_crc_status"] == "PASS"}
                                   for item in stations],
                      "output": str(args.output.resolve()) if args.output else None}, indent=2))


if __name__ == "__main__":
    main()

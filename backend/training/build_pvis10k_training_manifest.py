"""Build a point-in-time 12-station PVIS-10K training acquisition manifest."""
from __future__ import annotations

import argparse
import csv
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def load_json(path: Path | None) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8")) if path and path.is_file() else {}


def build_manifest(publisher_manifest: Path, download_root: Path,
                   verification_report: Path | None, chunk_size: int) -> dict[str, Any]:
    verification = load_json(verification_report)
    verified_by_station = {row["station_id"]: row for row in verification.get("stations", [])}
    stations = []
    with publisher_manifest.open(newline="", encoding="utf-8-sig") as stream:
        rows = [row for row in csv.DictReader(stream) if row["split"] == "train"]
    for row in rows:
        station = row["station_id"]
        archive_path = download_root / "archives" / row["archive"]
        log_path = download_root / "logs" / f"{station}.download.jsonl"
        completed_ranges: set[tuple[int, int]] = set()
        if log_path.is_file():
            for line in log_path.read_text(encoding="utf-8").splitlines():
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if event.get("result") == "RANGE_COMPLETE":
                    completed_ranges.add((int(event["range_start"]), int(event["range_end"])))
        expected_bytes = int(row["zip_bytes"])
        range_count = math.ceil(expected_bytes / chunk_size)
        verified = verified_by_station.get(station, {})
        state = verified.get("archive_state")
        size_ok = archive_path.is_file() and archive_path.stat().st_size == expected_bytes
        archive_result = {
            "station_id": station,
            "city": row["city"],
            "archive_filename": row["archive"],
            "archive_path": str(archive_path),
            "expected_size_bytes": expected_bytes,
            "actual_size_bytes": archive_path.stat().st_size if archive_path.is_file() else None,
            "publisher_sha256": row["sha256"].lower(),
            "computed_sha256": verified.get("actual_archive_sha256"),
            "download_status": "DOWNLOAD_COMPLETE" if size_ok else "DOWNLOADING",
            "checksum_status": "VERIFIED" if state in {
                "SHA256_VERIFIED", "ARCHIVE_VALID", "CONTENT_VERIFIED", "EXTRACTION_COMPLETE"
            } else "PENDING",
            "zip_status": verified.get("zip_crc_status", "NOT_CHECKED"),
            "content_status": "CONTENT_VERIFIED" if state in {
                "CONTENT_VERIFIED", "EXTRACTION_COMPLETE"
            } else "PENDING",
            "extraction_status": "EXTRACTED" if state == "EXTRACTION_COMPLETE" else "PENDING",
            "image_count_expected": int(row["image_count"]),
            "image_count_actual": verified.get("actual_image_count"),
            "annotation_count_expected": int(row["instance_count"]),
            "annotation_count_actual": verified.get("actual_annotation_count"),
            "extraction_path": verified.get("extraction_root", str(download_root / "train" / station)),
            "extraction_manifest_path": verified.get("extraction_manifest_path"),
            "completed_ranges": len(completed_ranges),
            "expected_ranges": range_count,
            "range_progress_is_not_archive_verification": True,
            "final_verification_status": "EXTRACTED" if state == "EXTRACTION_COMPLETE"
                else ("FAILED" if state == "FAILED" else "IN_PROGRESS"),
            "failure_reason": verified.get("failure_reason"),
        }
        stations.append(archive_result)
    return {
        "dataset": "PVIS-10K",
        "dataset_version": "1.0.0",
        "publisher_manifest": str(publisher_manifest.resolve()),
        "download_root": str(download_root.resolve()),
        "verification_report": str(verification_report.resolve()) if verification_report else None,
        "verification_scope": "official train split only; excludes all official test stations",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "station_count": len(stations),
        "fully_extracted_station_count": sum(s["final_verification_status"] == "EXTRACTED" for s in stations),
        "stations": stations,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publisher-manifest", required=True, type=Path)
    parser.add_argument("--download-root", required=True, type=Path)
    parser.add_argument("--verification-report", type=Path)
    parser.add_argument("--chunk-size", type=int, default=64 * 1024 * 1024)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.chunk_size <= 0:
        parser.error("--chunk-size must be positive")
    report = build_manifest(args.publisher_manifest, args.download_root,
                            args.verification_report, args.chunk_size)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(args.output.resolve()),
                      "station_count": report["station_count"],
                      "fully_extracted_station_count": report["fully_extracted_station_count"],
                      "states": {s["station_id"]: s["final_verification_status"]
                                 for s in report["stations"]}}, indent=2))


if __name__ == "__main__":
    main()

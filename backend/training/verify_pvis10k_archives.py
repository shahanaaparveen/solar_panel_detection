"""Idempotently verify and safely extract completed PVIS station archives.

This is a verifier/extractor, never a downloader. It only touches a station's
extraction path after archive bytes, publisher SHA-256, ZIP CRC and COCO content
all pass. Existing extraction trees are never overwritten or removed.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any
from uuid import uuid4


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def file_manifest(path: Path, relative: str) -> dict:
    return {"original_relative_path": relative, "sha256": sha256(path), "bytes": path.stat().st_size}


def _safe_zip_member(name: str) -> bool:
    normalized = name.replace("\\", "/")
    member = PurePosixPath(normalized)
    return not member.is_absolute() and ".." not in member.parts and bool(member.parts)


def _read_manifest_rows(path: Path, include_diagnostic: bool, split: str = "test",
                        stations: list[str] | None = None) -> list[dict[str, str]]:
    if split not in {"train", "test"}:
        raise ValueError(f"Unsupported PVIS split: {split}")
    with path.open(newline="", encoding="utf-8-sig") as stream:
        all_rows = list(csv.DictReader(stream))
    rows = [row for row in all_rows if row["split"] == split
            and (split != "test" or include_diagnostic or row["station_id"] != "024")]
    if stations:
        requested = set(stations)
        available = {row["station_id"] for row in rows}
        unknown = requested - available
        if unknown:
            raise ValueError(f"Station IDs outside the selected {split} split: {sorted(unknown)}")
        rows = [row for row in rows if row["station_id"] in requested]
    return rows


def _extraction_sidecar(download_root: Path, station: str, split: str) -> Path:
    name = f"{station}.extraction.json" if split == "test" else f"{split}_{station}.extraction.json"
    return download_root / "manifests" / name


def _verify_existing_extraction(target: Path, sidecar: Path, archive_sha: str,
                                expected_files: dict[str, dict], station: str,
                                dataset_version: str, split: str) -> dict | None:
    if not target.is_dir():
        return None
    if sidecar.is_file():
        try:
            saved = json.loads(sidecar.read_text(encoding="utf-8"))
            if saved.get("archive_sha256") == archive_sha and saved.get("station_id") == station:
                saved_files = {item.get("original_relative_path"): item for item in saved.get("files", [])}
                ok = True
                for rel, record in expected_files.items():
                    saved_record = saved_files.get(rel, {})
                    extracted_rel = saved_record.get("extracted_relative_path", rel)
                    path = target / PurePosixPath(extracted_rel)
                    if not path.is_file() or path.stat().st_size != record["bytes"] or sha256(path) != record["sha256"]:
                        ok = False
                        break
                payload_root = target / PurePosixPath(saved.get("payload_root_relative", "."))
                actual_files = sum(1 for p in payload_root.rglob("*") if p.is_file())
                if ok and actual_files == len(expected_files):
                    return saved
        except (OSError, ValueError, KeyError):
            pass
    # Recover downloader-created nested `<split>/<station>/<split>/<station>` trees
    # or an interrupted publication only after every extracted byte matches the
    # verified ZIP content. The pre-existing tree is never moved or overwritten.
    candidates = [(target, Path(".")), (target / split / station, Path(split) / station)]
    for payload_root, relative_root in candidates:
        if not payload_root.is_dir():
            continue
        actual_files = [p for p in payload_root.rglob("*") if p.is_file()]
        if len(actual_files) != len(expected_files):
            continue
        rebuilt = {}
        valid = True
        for rel, expected in expected_files.items():
            path = payload_root / PurePosixPath(rel)
            if not path.is_file() or path.stat().st_size != expected["bytes"] or sha256(path) != expected["sha256"]:
                valid = False
                break
            rebuilt[rel] = {**expected, "extracted_relative_path": (relative_root / PurePosixPath(rel)).as_posix()}
        if valid:
            return {
                "dataset_version": dataset_version, "station_id": station, "split": split,
                "archive_sha256": archive_sha, "files": list(rebuilt.values()),
                "file_count": len(rebuilt), "recovered_existing_extraction": True,
                "payload_root_relative": relative_root.as_posix(),
            }
    return None


def verify_station(row: dict[str, str], download_root: Path, *, dataset_version: str,
                   chunk_size: int, extract: bool) -> dict[str, Any]:
    station, archive_name, split = row["station_id"], row["archive"], row["split"]
    expected_size = int(row["zip_bytes"])
    archive_path = download_root / "archives" / archive_name
    part_dir = download_root / "archives" / station
    ranges = []
    for start in range(0, expected_size, chunk_size):
        end = min(start + chunk_size, expected_size) - 1
        path = part_dir / f"{start:012d}-{end:012d}.part"
        expected_length = end - start + 1
        ranges.append({"start": start, "end": end, "bytes": expected_length,
                       "complete": path.is_file() and path.stat().st_size == expected_length,
                       "path": str(path)})
    missing = [[item["start"], item["end"]] for item in ranges if not item["complete"]]
    result: dict[str, Any] = {
        "station_id": station, "split": row["split"], "city": row["city"],
        "evaluation_role": row["evaluation_role"], "archive": archive_name,
        "archive_path": str(archive_path), "expected_size_bytes": expected_size,
        "expected_sha256": row["sha256"].lower(),
        "publisher_image_count": int(row["image_count"]),
        "publisher_annotation_count": int(row["instance_count"]),
        "publisher_file_count": int(row["file_count"]),
        "completed_range_count": sum(item["complete"] for item in ranges),
        "incomplete_range_count": len(missing),
        "completed_range_bytes": sum(item["bytes"] for item in ranges if item["complete"]),
        "missing_ranges": missing, "ranges": ranges,
        "actual_archive_size_bytes": archive_path.stat().st_size if archive_path.is_file() else None,
        "actual_archive_sha256": None, "zip_crc_status": "NOT_CHECKED",
        "internal_manifest_path": None, "actual_image_count": None,
        "actual_annotation_count": None, "actual_file_count": None,
        "image_references_valid": None, "annotation_image_ids_valid": None,
        "station_identity_valid": None, "archive_state": "DOWNLOAD_IN_PROGRESS",
        "extraction_state": "NOT_STARTED", "extraction_root": str(download_root / split / station),
        "retry_history": "UNRECORDED_BY_ACTIVE_DOWNLOADER",
        "state_history": ["DOWNLOAD_IN_PROGRESS"],
    }
    # A publisher-sized final archive is independently verifiable even when its
    # original range-part files are absent (for example, an already-downloaded
    # source archive copied into the isolated acquisition root). Ranges are
    # transfer-resume state, not a prerequisite for archive integrity checks.
    if not archive_path.is_file():
        return result
    if archive_path.stat().st_size != expected_size:
        result["archive_state"] = "FAILED"
        result["failure_reason"] = (
            f"Final archive size {archive_path.stat().st_size} differs from publisher size {expected_size}."
        )
        return result
    result["archive_state"] = "DOWNLOAD_COMPLETE"
    result["state_history"].append("DOWNLOAD_COMPLETE")
    observed_sha = sha256(archive_path)
    result["actual_archive_sha256"] = observed_sha
    if observed_sha != row["sha256"].lower():
        result["archive_state"] = "FAILED"
        result["failure_reason"] = "Publisher SHA-256 mismatch."
        return result
    result["archive_state"] = "SHA256_VERIFIED"
    result["state_history"].append("SHA256_VERIFIED")
    try:
        with zipfile.ZipFile(archive_path) as archive:
            bad_member = archive.testzip()
            result["zip_crc_status"] = "PASS" if bad_member is None else f"FAIL:{bad_member}"
            if bad_member is not None:
                raise ValueError(f"ZIP CRC failed for {bad_member}")
            result["archive_state"] = "ARCHIVE_VALID"
            result["state_history"].append("ARCHIVE_VALID")
            infos = [info for info in archive.infolist() if not info.is_dir()]
            if any(not _safe_zip_member(info.filename) for info in infos):
                raise ValueError("Archive contains an unsafe path.")
            station_root = PurePosixPath(split) / station
            manifests = [info.filename for info in infos
                         if PurePosixPath(info.filename) == station_root / "instances.json"]
            if len(manifests) != 1:
                raise ValueError(f"Expected exactly {split}/<station>/instances.json in the archive.")
            manifest_name = manifests[0]
            coco = json.loads(archive.read(manifest_name))
            images = coco.get("images", [])
            annotations = coco.get("annotations", [])
            expected_image_paths = {(station_root / "images" / Path(item["file_name"]).name).as_posix()
                                    for item in images}
            image_members = {PurePosixPath(info.filename).as_posix() for info in infos
                             if PurePosixPath(info.filename).suffix.lower() in {".jpg", ".jpeg"}}
            image_ids = {item["id"] for item in images}
            valid_annotation_ids = all(item.get("image_id") in image_ids for item in annotations)
            structure_valid = image_members == expected_image_paths
            station_valid = all(PurePosixPath(info.filename).is_relative_to(station_root)
                                for info in infos)
            actual_file_count = len(infos)
            total_uncompressed = sum(info.file_size for info in infos)
            counts_valid = (
                len(images) == int(row["image_count"])
                and len(annotations) == int(row["instance_count"])
                and actual_file_count == int(row["file_count"])
                and ("uncompressed_bytes" not in row or total_uncompressed == int(row["uncompressed_bytes"]))
            )
            result.update({
                "internal_manifest_path": manifest_name,
                "actual_image_count": len(images), "actual_annotation_count": len(annotations),
                "actual_file_count": actual_file_count, "actual_uncompressed_bytes": total_uncompressed,
                "image_references_valid": structure_valid,
                "annotation_image_ids_valid": valid_annotation_ids,
                "station_identity_valid": station_valid,
            })
            if not (structure_valid and valid_annotation_ids and station_valid and counts_valid):
                result["archive_state"] = "FAILED"
                result["failure_reason"] = "ZIP content identity, references or publisher counts did not match."
                return result
            result["archive_state"] = "CONTENT_VERIFIED"
            result["state_history"].append("CONTENT_VERIFIED")
            result["verified_files"] = [
                {"original_relative_path": PurePosixPath(info.filename).relative_to(station_root).as_posix(),
                 "bytes": info.file_size}
                for info in infos
            ]
            if not extract:
                result["extraction_state"] = "CONTENT_VERIFIED_EXTRACTION_DISABLED"
                return result
            target = download_root / split / station
            sidecar = _extraction_sidecar(download_root, station, split)
            expected_files: dict[str, dict] = {}
            for info in infos:
                rel = PurePosixPath(info.filename).relative_to(station_root).as_posix()
                digest = hashlib.sha256(archive.read(info)).hexdigest()
                expected_files[rel] = {"original_relative_path": rel, "bytes": info.file_size,
                                       "sha256": digest, "source_archive": archive_name,
                                       "station_id": station, "dataset_version": dataset_version}
            existing = _verify_existing_extraction(target, sidecar, observed_sha, expected_files,
                                                  station, dataset_version, split)
            if existing is not None:
                sidecar.parent.mkdir(parents=True, exist_ok=True)
                _write_json_atomic(sidecar, existing)
                result["archive_state"] = "EXTRACTION_COMPLETE"
                result["state_history"].append("EXTRACTION_COMPLETE")
                result["extraction_state"] = "EXTRACTION_COMPLETE"
                result["extraction_manifest_path"] = str(sidecar)
                return result
            if target.exists():
                result["extraction_state"] = "FAILED"
                result["failure_reason"] = "Extraction destination exists but does not match verified archive; preserved without overwrite."
                return result
            stage_root = download_root / ".staging" / f"{station}.{uuid4().hex}"
            stage_target = stage_root / "test" / station
            stage_target.mkdir(parents=True, exist_ok=False)
            try:
                for info in infos:
                    rel = PurePosixPath(info.filename).relative_to(station_root)
                    destination = stage_target.joinpath(*rel.parts)
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    with archive.open(info) as source, destination.open("wb") as output:
                        while block := source.read(8 * 1024 * 1024):
                            output.write(block)
                for rel, expected in expected_files.items():
                    path = stage_target / PurePosixPath(rel)
                    if path.stat().st_size != expected["bytes"] or sha256(path) != expected["sha256"]:
                        raise ValueError(f"Extracted file failed verification: {rel}")
                target.parent.mkdir(parents=True, exist_ok=True)
                os.replace(stage_target, target)
                sidecar.parent.mkdir(parents=True, exist_ok=True)
                manifest = {
                    "dataset_version": dataset_version, "station_id": station, "split": split,
                    "source_archive": archive_name, "archive_sha256": observed_sha,
                    "verified_at_utc": datetime.now(timezone.utc).isoformat(),
                    "file_count": len(expected_files),
                    "payload_root_relative": ".",
                    "files": [{**record, "extracted_relative_path": rel}
                              for rel, record in expected_files.items()],
                }
                _write_json_atomic(sidecar, manifest)
                result["archive_state"] = "EXTRACTION_COMPLETE"
                result["state_history"].append("EXTRACTION_COMPLETE")
                result["extraction_state"] = "EXTRACTION_COMPLETE"
                result["extraction_file_count"] = len(expected_files)
                result["extraction_manifest_path"] = str(sidecar)
            except Exception:
                # Preserve staging output for inspection/resume; never delete it.
                raise
    except (OSError, zipfile.BadZipFile, json.JSONDecodeError, ValueError, KeyError) as exc:
        result["archive_state"] = "FAILED"
        result["failure_reason"] = f"{type(exc).__name__}: {exc}"
    return result


def _write_json_atomic(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
    try:
        temp.write_text(json.dumps(value, indent=2), encoding="utf-8")
        os.replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publisher-manifest", required=True, type=Path)
    parser.add_argument("--download-root", required=True, type=Path)
    parser.add_argument("--dataset-version", default="PVIS-10K-v1.0.0")
    parser.add_argument("--chunk-size", type=int, default=64 * 1024 * 1024)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--split", choices=("train", "test"), default="test")
    parser.add_argument("--stations", nargs="+", help="Optional exact station IDs within --split.")
    parser.add_argument("--verify-only", action="store_true", help="Verify content but do not extract.")
    parser.add_argument("--include-diagnostic-024", action="store_true")
    args = parser.parse_args()
    rows = _read_manifest_rows(args.publisher_manifest, args.include_diagnostic_024,
                               split=args.split, stations=args.stations)
    stations = [verify_station(row, args.download_root, dataset_version=args.dataset_version,
                               chunk_size=args.chunk_size, extract=not args.verify_only)
                for row in rows]
    report = {
        "dataset": "PVIS-10K", "dataset_version": args.dataset_version,
        "publisher_manifest": str(args.publisher_manifest.resolve()),
        "download_root": str(args.download_root.resolve()),
        "diagnostic_station_024_included": args.include_diagnostic_024,
        "policy": "No final evaluation or tuning; station 024 remains diagnostic-only by default.",
        "stations": stations,
        "counts": {state: sum(item["archive_state"] == state for item in stations)
                   for state in ("DOWNLOAD_IN_PROGRESS", "DOWNLOAD_COMPLETE", "SHA256_VERIFIED",
                                 "ARCHIVE_VALID", "CONTENT_VERIFIED", "EXTRACTION_COMPLETE", "FAILED")},
    }
    _write_json_atomic(args.output, report)
    print(json.dumps({"output": str(args.output.resolve()), "station_count": len(stations),
                      "states": {item["station_id"]: item["archive_state"] for item in stations}}, indent=2))


if __name__ == "__main__":
    main()

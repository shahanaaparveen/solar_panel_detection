"""Retrying, range-resumable continuation for the existing PVIS-10K download.

This script does not extract archives. It preserves complete chunks, resumes a
short chunk from its exact next byte, logs every attempt, and only publishes a
reassembled archive after the full publisher SHA-256 matches. It is safe to run
only when no other process is downloading these same stations.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import csv
import hashlib
import json
import os
import random
import re
import time
import urllib.request
from datetime import datetime, timezone
from http.client import IncompleteRead
from pathlib import Path
from threading import Lock
from uuid import uuid4
import zipfile


URL_BASE = "https://zenodo.org/api/records/23886365/files/{}/content"
DEFAULT_MANIFEST = Path(r"D:\SolarInspectData\phase3_2026-11-30\pvis_10k_v1\archive_manifest.csv")
DEFAULT_ROOT = Path(r"D:\SolarInspectData\phase4_2026-12-01\official_test")
_LOG_LOCK = Lock()


def select_station_rows(rows: list[dict[str, str]], split: str,
                        stations: list[str] | None = None) -> list[dict[str, str]]:
    """Select exact publisher stations without crossing official splits."""
    if split not in {"train", "test"}:
        raise ValueError(f"Unsupported PVIS split: {split}")
    selected = [row for row in rows
                if row["split"] == split
                and not (split == "test" and row["station_id"] == "024")]
    if stations:
        requested = set(stations)
        available = {row["station_id"] for row in selected}
        unknown = requested - available
        if unknown:
            raise ValueError(
                f"Refusing station IDs outside the official {split} split: {sorted(unknown)}"
            )
        selected = [row for row in selected if row["station_id"] in requested]
    return selected


def resolve_download_root(split: str, download_root: Path | None) -> Path:
    """Keep acquired training archives outside the held-out test tree."""
    if split not in {"train", "test"}:
        raise ValueError(f"Unsupported PVIS split: {split}")
    if download_root is None:
        if split == "train":
            raise ValueError("--split train requires an explicit, separate --download-root.")
        return DEFAULT_ROOT
    resolved = download_root.resolve()
    if split == "train":
        test_root = DEFAULT_ROOT.resolve()
        try:
            common = Path(os.path.commonpath((str(resolved), str(test_root))))
        except ValueError:
            common = None  # Different filesystem roots are physically separate.
        if common in {resolved, test_root}:
            raise ValueError("Training archives must be stored outside and separate from held-out test data.")
    return download_root


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _log_attempt(path: Path, event: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(event, separators=(",", ":")) + "\n"
    with _LOG_LOCK, path.open("a", encoding="utf-8") as stream:
        stream.write(line)
        stream.flush()


def fetch_range(row: dict[str, str], start: int, end: int, *,
                parts_dir: Path, chunk_size: int, max_attempts: int,
                timeout: int, log_path: Path, urlopen=None) -> Path:
    """Fetch/resume one range, appending only bytes from an exact 206 response."""
    opener = urlopen or urllib.request.urlopen
    target = parts_dir / f"{start:012d}-{end:012d}.part"
    expected_size = end - start + 1
    parts_dir.mkdir(parents=True, exist_ok=True)
    existing_size = target.stat().st_size if target.exists() else 0
    if existing_size > expected_size:
        raise RuntimeError(f"Existing range is longer than publisher range; preserved: {target}")
    if existing_size == expected_size:
        return target

    for attempt in range(1, max_attempts + 1):
        existing_size = target.stat().st_size if target.exists() else 0
        if existing_size == expected_size:
            return target
        offset = start + existing_size
        requested_end = end
        expected_response_size = requested_end - offset + 1
        request = urllib.request.Request(
            URL_BASE.format(row["archive"]),
            headers={"Range": f"bytes={offset}-{requested_end}",
                     "User-Agent": "SolarInspectPVIS-Resume/1.0"},
        )
        started = time.time()
        bytes_written = 0
        response_status = None
        try:
            with opener(request, timeout=timeout) as response:
                response_status = getattr(response, "status", None)
                content_range = response.headers.get("Content-Range", "")
                expected_range = f"bytes {offset}-{requested_end}/{int(row['zip_bytes'])}"
                if response_status != 206 or content_range.strip() != expected_range:
                    raise RuntimeError(
                        f"Expected HTTP 206 Content-Range {expected_range!r}; "
                        f"received status={response_status}, Content-Range={content_range!r}"
                    )
                if response.headers.get("Content-Length") not in (None, str(expected_response_size)):
                    raise RuntimeError("Response Content-Length does not match requested byte range.")
                with target.open("ab") as destination:
                    remaining = expected_response_size
                    while remaining:
                        try:
                            block = response.read(min(chunk_size, remaining))
                        except IncompleteRead as exc:
                            partial = bytes(exc.partial or b"")
                            if partial:
                                destination.write(partial)
                                bytes_written += len(partial)
                                remaining -= len(partial)
                            destination.flush()
                            raise RuntimeError(
                                f"HTTP body ended early after {bytes_written} bytes in this attempt."
                            ) from exc
                        if not block:
                            destination.flush()
                            raise RuntimeError(
                                f"HTTP body ended early; {remaining} response bytes are still missing."
                            )
                        destination.write(block)
                        bytes_written += len(block)
                        remaining -= len(block)
                    destination.flush()
                    import os
                    os.fsync(destination.fileno())
            observed_size = target.stat().st_size
            if observed_size != expected_size:
                raise RuntimeError(f"Range size {observed_size} differs from expected {expected_size}.")
            _log_attempt(log_path, {
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "station_id": row["station_id"], "archive": row["archive"],
                "range_start": start, "range_end": end, "request_start": offset,
                "attempt": attempt, "http_status": response_status,
                "bytes_received": bytes_written, "part_bytes": observed_size,
                "result": "RANGE_COMPLETE", "elapsed_seconds": round(time.time() - started, 3),
            })
            return target
        except Exception as exc:
            observed_size = target.stat().st_size if target.exists() else 0
            _log_attempt(log_path, {
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "station_id": row["station_id"], "archive": row["archive"],
                "range_start": start, "range_end": end, "request_start": offset,
                "attempt": attempt, "http_status": response_status,
                "bytes_received": bytes_written, "part_bytes": observed_size,
                "result": "RETRY" if attempt < max_attempts else "FAILED",
                "error_type": type(exc).__name__, "error": str(exc),
                "elapsed_seconds": round(time.time() - started, 3),
            })
            if attempt == max_attempts:
                raise
            time.sleep(min(60.0, 2.0 ** (attempt - 1)) + random.uniform(0.0, 1.0))
    raise AssertionError("Unreachable range retry loop.")


def download_station(row: dict[str, str], root: Path, *, chunk_size: int,
                     range_workers: int, max_attempts: int, timeout: int) -> dict:
    station, size = row["station_id"], int(row["zip_bytes"])
    archive_path = root / "archives" / row["archive"]
    parts_dir = root / "archives" / station
    log_path = root / "logs" / f"{station}.download.jsonl"
    if archive_path.is_file():
        observed = archive_path.stat().st_size
        digest = sha256(archive_path) if observed == size else None
        if observed == size and digest == row["sha256"].lower():
            with zipfile.ZipFile(archive_path) as archive:
                bad = archive.testzip()
            if bad is None:
                return {"station_id": station, "state": "ARCHIVE_VALID_ALREADY_PRESENT",
                        "archive_path": str(archive_path), "bytes": size, "sha256": digest}
        # Do not replace or rename a pre-existing archive whose integrity is unknown.
        raise RuntimeError(f"Existing archive is not publisher-verified; preserved without overwrite: {archive_path}")

    tasks = [(start, min(start + chunk_size, size) - 1)
             for start in range(0, size, chunk_size)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=range_workers) as pool:
        futures = [pool.submit(fetch_range, row, start, end,
                               parts_dir=parts_dir, chunk_size=8 * 1024 * 1024,
                               max_attempts=max_attempts, timeout=timeout,
                               log_path=log_path)
                   for start, end in tasks]
        parts = [future.result() for future in futures]

    assembling = archive_path.with_name(f".{archive_path.name}.{uuid4().hex}.assembling")
    try:
        with assembling.open("xb") as destination:
            for part in parts:
                expected_part = min(chunk_size, size - int(part.stem.split("-")[0]))
                if part.stat().st_size != expected_part:
                    raise RuntimeError(f"Incomplete range refused during assembly: {part}")
                with part.open("rb") as source:
                    while block := source.read(8 * 1024 * 1024):
                        destination.write(block)
            destination.flush()
            import os
            os.fsync(destination.fileno())
        observed_size = assembling.stat().st_size
        observed_sha = sha256(assembling)
        if observed_size != size or observed_sha.lower() != row["sha256"].lower():
            raise RuntimeError(
                f"Assembled archive failed publisher integrity: bytes={observed_size}/{size}, "
                f"sha256={observed_sha}/{row['sha256']}"
            )
        with zipfile.ZipFile(assembling) as archive:
            bad = archive.testzip()
        if bad is not None:
            raise RuntimeError(f"Assembled ZIP CRC failure: {bad}")
        archive_path.parent.mkdir(parents=True, exist_ok=True)
        if archive_path.exists():
            raise RuntimeError(f"Archive path appeared during assembly; refusing overwrite: {archive_path}")
        assembling.replace(archive_path)
        return {"station_id": station, "state": "ARCHIVE_VALID",
                "archive_path": str(archive_path), "bytes": size, "sha256": observed_sha,
                "completed_ranges": len(parts), "retry_log": str(log_path)}
    finally:
        # Keep failed assembly artifacts for inspection; only the UUID staging
        # filename is retained if integrity verification fails.
        pass


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publisher-manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--download-root", type=Path,
                        help="Separate destination; train downloads require an explicit root.")
    parser.add_argument("--split", choices=("train", "test"), default="test",
                        help="Publisher split to download (default: final test stations).")
    parser.add_argument("--chunk-size", type=int, default=64 * 1024 * 1024)
    parser.add_argument("--station-workers", type=int, default=3)
    parser.add_argument("--range-workers", type=int, default=6)
    parser.add_argument("--max-attempts", type=int, default=12)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--stations", nargs="+", help="Optional exact station IDs within --split.")
    args = parser.parse_args()
    if min(args.chunk_size, args.station_workers, args.range_workers, args.max_attempts, args.timeout) <= 0:
        raise SystemExit("Chunk size, worker counts, attempts and timeout must all be positive.")
    with args.publisher_manifest.open(newline="", encoding="utf-8-sig") as stream:
        manifest_rows = list(csv.DictReader(stream))
    try:
        rows = select_station_rows(manifest_rows, args.split, args.stations)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    try:
        download_root = resolve_download_root(args.split, args.download_root)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    download_root.mkdir(parents=True, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.station_workers) as pool:
        futures = [pool.submit(download_station, row, download_root,
                               chunk_size=args.chunk_size, range_workers=args.range_workers,
                               max_attempts=args.max_attempts, timeout=args.timeout)
                   for row in rows]
        for future in concurrent.futures.as_completed(futures):
            print(json.dumps(future.result()), flush=True)


if __name__ == "__main__":
    main()

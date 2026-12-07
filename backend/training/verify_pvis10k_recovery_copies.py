"""Hash-verify copied PVIS-10K crop station trees without modifying inputs."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def station_files(root: Path, station: str) -> dict[str, Path]:
    base = root / station
    if not base.is_dir():
        return {}
    return {str(path.relative_to(base)).replace("\\", "/"): path
            for path in base.rglob("*") if path.is_file()}


def verify_copies(source_root: Path, recovery_root: Path, stations: list[str],
                  jsonl_path: Path, summary_path: Path,
                  progress_every: int = 1000) -> dict[str, Any]:
    if jsonl_path.exists() or summary_path.exists():
        raise FileExistsError("Refusing to overwrite an existing recovery manifest")
    jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    stations_summary = {}
    global_count = 0
    mismatches = []
    records_hash = hashlib.sha256()
    temp_path = jsonl_path.with_name(jsonl_path.name + ".partial")
    if temp_path.exists():
        raise FileExistsError(f"Refusing to overwrite partial manifest: {temp_path}")
    try:
        with temp_path.open("x", encoding="utf-8", newline="\n") as stream:
            for station in stations:
                source_files = station_files(source_root, station)
                recovery_files = station_files(recovery_root, station)
                source_names, recovery_names = set(source_files), set(recovery_files)
                station_rows = 0
                for relative_path in sorted(source_names | recovery_names):
                    source = source_files.get(relative_path)
                    recovered = recovery_files.get(relative_path)
                    source_hash = sha256(source) if source else None
                    recovery_hash = sha256(recovered) if recovered else None
                    same = bool(source and recovered and source_hash == recovery_hash)
                    row = {
                        "station_id": station,
                        "relative_path": relative_path,
                        "source_bytes": source.stat().st_size if source else None,
                        "recovery_bytes": recovered.stat().st_size if recovered else None,
                        "source_sha256": source_hash,
                        "recovery_sha256": recovery_hash,
                        "status": "MATCH" if same else "MISSING_OR_DIFFERENT",
                    }
                    encoded = (json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
                    stream.write(encoded.decode("utf-8"))
                    records_hash.update(encoded)
                    station_rows += 1
                    global_count += 1
                    if not same:
                        mismatches.append(row)
                    if progress_every and global_count % progress_every == 0:
                        print(f"[copy-audit] files {global_count}; mismatches={len(mismatches)}", flush=True)
                stations_summary[station] = {
                    "source_file_count": len(source_files),
                    "recovery_file_count": len(recovery_files),
                    "source_image_count": sum(name.startswith("images/") for name in source_names),
                    "recovery_image_count": sum(name.startswith("images/") for name in recovery_names),
                    "verified_file_count": station_rows - sum(
                        row["station_id"] == station for row in mismatches),
                    "mismatch_count": sum(row["station_id"] == station for row in mismatches),
                }
        temp_path.replace(jsonl_path)
    except Exception:
        # Keep any partial report as evidence; never delete/replace it silently.
        raise
    summary = {
        "schema_version": "pvis10k-recovery-copy-manifest-v1",
        "hash_algorithm": "SHA-256",
        "source_root": str(source_root.resolve()),
        "recovery_root": str(recovery_root.resolve()),
        "stations": stations_summary,
        "file_record_count": global_count,
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
        "jsonl_sha256": records_hash.hexdigest(),
    }
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--recovery-root", type=Path, required=True)
    parser.add_argument("--stations", nargs="+", required=True)
    parser.add_argument("--jsonl", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--progress-every", type=int, default=1000)
    args = parser.parse_args()
    result = verify_copies(args.source_root, args.recovery_root, args.stations,
                           args.jsonl, args.summary, args.progress_every)
    print(json.dumps({"files": result["file_record_count"],
                      "mismatches": result["mismatch_count"],
                      "jsonl_sha256": result["jsonl_sha256"]}, indent=2))
    if result["mismatch_count"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

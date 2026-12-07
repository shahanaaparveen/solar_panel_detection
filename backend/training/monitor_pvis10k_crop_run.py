"""Create a read-only status snapshot for the official external PVIS crop run."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

STATIONS = ("009", "010", "012", "016", "017", "018", "019", "020", "021", "029", "033", "034")
START_RE = re.compile(r"STATION_START=(\d{3})\s+(\S+)")
DONE_RE = re.compile(r"STATION_DONE=(\d{3})\s+(\S+)")
PROGRESS_RE = re.compile(r"\[(\d+)/(\d+)\]\s+make sample:")
COCO_PROGRESS_RE = re.compile(r":\s*(\d+)%.*?\|\s*(\d+)/(\d+)\s*\[")
SUMMARY_RE = re.compile(
    r"汇总：缺失切片\s*(\d+)，额外旧切片\s*(\d+)，无效源实例\s*(\d+)，"
    r"零像素\s*(\d+)，框宽/高\s*<\s*5\s*过滤\s*(\d+)"
)


def sha_safe_json(path: Path) -> dict[str, Any] | None:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError):
        return None


def station_files(path: Path) -> tuple[int, int, int]:
    images = annotations = image_bytes = 0
    for child in path.iterdir() if path.is_dir() else ():
        if child.is_dir() and child.name == "images":
            with __import__("os").scandir(child) as it:
                for entry in it:
                    if entry.is_file() and entry.name.lower().endswith(".jpg"):
                        images += 1
                        image_bytes += entry.stat().st_size
        elif child.is_file() and child.name == "instances.json":
            data = sha_safe_json(child)
            if data:
                annotations = len(data.get("annotations", []))
    return images, annotations, image_bytes


def run_snapshot(log_path: Path, output_root: Path, container_id: str) -> dict[str, Any]:
    log = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else ""
    lines = log.splitlines()
    started: dict[str, str] = {}
    completed: dict[str, str] = {}
    summaries: dict[str, dict[str, int]] = {}
    station = None
    progress = None
    errors: dict[str, list[str]] = {}

    for line in lines:
        start = START_RE.search(line)
        if start:
            station = start.group(1)
            started[station] = start.group(2)
            progress = None
        done = DONE_RE.search(line)
        if done:
            completed[done.group(1)] = done.group(2)
        if station:
            summary = SUMMARY_RE.search(line)
            if summary:
                summaries[station] = dict(zip(
                    ("missing_tiles", "extra_tiles", "invalid_source_instances",
                     "zero_pixel_masks", "below_min_bbox_size"),
                    map(int, summary.groups())))
            if any(marker in line for marker in ("Traceback", "JPEG crop failed", "❌", "ERROR:")):
                errors.setdefault(station, []).append(line[-500:])
            match = PROGRESS_RE.search(line)
            if match:
                progress = {"station_id": station, "stage": "image_tiles", "current": int(match.group(1)),
                            "total": int(match.group(2)),
                            "percent": round(int(match.group(1)) / max(int(match.group(2)), 1) * 100, 2)}
            match = COCO_PROGRESS_RE.search(line)
            if match:
                progress = {"station_id": station, "stage": "polygon_coco", "current": int(match.group(2)),
                            "total": int(match.group(3)), "percent": int(match.group(1))}

    station_rows = []
    for station_id in STATIONS:
        path = output_root / "train-crop" / station_id
        crop_json = path / "instances.json"
        upstream_report = path / "instances.report.json"
        audit_path = path.parent.parent / "audits" / f"crop_geometry_{station_id}.json"
        # Existing external audit naming may instead be stored under the shared report root.
        if not audit_path.is_file():
            audit_path = Path(r"D:\SolarInspectTraining\reports") / f"phase8_crop_geometry_audit_station_{station_id}.json"
        coco = sha_safe_json(crop_json)
        upstream = sha_safe_json(upstream_report)
        audit = sha_safe_json(audit_path)
        tile_files, _, tile_bytes = station_files(path)
        crop_images = len(coco.get("images", [])) if coco else None
        crop_annotations = len(coco.get("annotations", [])) if coco else None
        counts = (upstream or {}).get("counts", {})
        valid_crop = bool(
            station_id in completed and coco and upstream
            and crop_images == counts.get("expected_patches")
            and crop_images == tile_files
            and crop_annotations == counts.get("kept")
        )
        if valid_crop and audit is not None:
            audit_state = "PASS" if audit.get("issue_count") == 0 else "FAIL"
            state = "AUDIT_PASS" if audit_state == "PASS" else "AUDIT_FAIL"
        else:
            audit_state = "PENDING" if valid_crop else "PENDING"
            if valid_crop:
                state = "CROP_COMPLETE_AUDIT_PENDING"
            elif station_id in completed:
                state = "COMPLETION_MARKER_WITH_OUTPUT_MISMATCH"
            elif station_id in started:
                state = "IN_PROGRESS"
            else:
                state = "NOT_STARTED"
        files = [f for f in path.rglob("*") if f.is_file()] if path.exists() else []
        size = sum(f.stat().st_size for f in files)
        temp_files = [f for f in files if f.name.endswith((".annotations.tmp", ".coco.tmp", ".tmp"))]
        temp_bytes = sum(f.stat().st_size for f in temp_files)
        station_rows.append({
            "station_id": station_id,
            "start_time_utc": started.get(station_id),
            "completion_time_utc": completed.get(station_id),
            "completion_marker_present": station_id in completed,
            "tile_file_count": tile_files,
            "coco_tile_count": crop_images,
            "crop_annotation_count": crop_annotations,
            "crop_image_bytes": tile_bytes,
            "upstream_counts": counts or None,
            "output_bytes": size,
            "temporary_file_count": len(temp_files),
            "temporary_file_bytes": temp_bytes,
            "upstream_report_present": upstream is not None,
            "coco_present": coco is not None,
            "audit_report": str(audit_path) if audit is not None else None,
            "audit_state": audit_state,
            "processing_errors": errors.get(station_id, []),
            "state": state,
        })

    container = None
    if container_id:
        result = subprocess.run(["docker", "inspect", container_id], capture_output=True,
                                text=True, check=False)
        if result.returncode == 0:
            try:
                item = json.loads(result.stdout)[0]
                container = {
                    "id": item.get("Id"), "status": item.get("State", {}).get("Status"),
                    "started_at": item.get("State", {}).get("StartedAt"),
                    "command": item.get("Config", {}).get("Cmd"),
                }
                top = subprocess.run(["docker", "top", container_id], capture_output=True,
                                     text=True, check=False)
                container["process_identity"] = top.stdout.strip() if top.returncode == 0 else top.stderr.strip()
            except (IndexError, json.JSONDecodeError):
                container = {"id": container_id, "inspect_error": "invalid docker inspect output"}
        else:
            container = {"id": container_id, "inspect_error": result.stderr.strip()}

    usage = shutil.disk_usage(output_root.anchor or ".")
    all_jpegs = sum(row["tile_file_count"] for row in station_rows)
    all_bytes = sum(row["output_bytes"] for row in station_rows)
    image_bytes = sum(row["crop_image_bytes"] for row in station_rows)
    temporary_file_count = sum(row["temporary_file_count"] for row in station_rows)
    temporary_file_bytes = sum(row["temporary_file_bytes"] for row in station_rows)
    mean_tile_bytes = image_bytes / all_jpegs if all_jpegs else 0
    target_candidate_tiles = 5266 * 108
    remaining_candidate_tiles = max(0, target_candidate_tiles - all_jpegs)
    estimated_remaining_image_bytes = int(remaining_candidate_tiles * mean_tile_bytes)
    reserved_training_and_audit_bytes = 12 * 1024**3
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "container": container,
        "log_path": str(log_path), "output_root": str(output_root),
        "current_progress": progress,
        "output_totals": {"crop_jpeg_count": all_jpegs, "output_bytes": all_bytes,
                          "crop_image_bytes": image_bytes,
                          "temporary_file_count": temporary_file_count,
                          "temporary_file_bytes": temporary_file_bytes,
                          "mean_crop_jpeg_bytes": round(mean_tile_bytes, 1),
                          "candidate_tiles_before_empty_window_rule": target_candidate_tiles,
                          "remaining_candidate_tiles": remaining_candidate_tiles,
                          "estimated_remaining_crop_jpeg_bytes": estimated_remaining_image_bytes,
                          "reserved_training_and_audit_bytes": reserved_training_and_audit_bytes,
                          "estimated_free_after_remaining_crops_and_reserve_bytes":
                              usage.free - estimated_remaining_image_bytes - reserved_training_and_audit_bytes},
        "disk": {"drive": output_root.drive, "free_bytes": usage.free,
                 "free_gib": round(usage.free / 1024**3, 2),
                 "total_bytes": usage.total},
        "stations": station_rows,
        "notes": [
            "A log completion marker is accepted only when crop JSON, upstream report, tile count and annotation count agree.",
            "AUDIT_PASS requires the independent crop auditor report with zero issues.",
            "This status snapshot does not inspect or modify the official test stations.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", required=True, type=Path)
    parser.add_argument("--output-root", required=True, type=Path)
    parser.add_argument("--container-id", default="")
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()
    report = run_snapshot(args.log, args.output_root, args.container_id)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"report": str(args.report), "current_progress": report["current_progress"],
                      "disk_free_gib": report["disk"]["free_gib"],
                      "station_states": {row["station_id"]: row["state"] for row in report["stations"]}},
                     indent=2))


if __name__ == "__main__":
    main()

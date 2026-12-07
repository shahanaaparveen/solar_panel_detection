"""Calibrate a frozen box detector on saved PVIS validation predictions only."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from backend.evaluation.dataset_loader import load_yolo_dataset
from backend.evaluation.detection_metrics import compute_detection_metrics


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--validation-report", required=True, type=Path,
                        help="Existing evaluator JSON containing saved predictions")
    parser.add_argument("--dataset", required=True, type=Path,
                        help="Prepared dataset root used by the validation report")
    parser.add_argument("--thresholds", nargs="+", required=True, type=float)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    source = json.loads(args.validation_report.read_text(encoding="utf-8"))
    dataset_info = source.get("dataset", {})
    if dataset_info.get("split") != "validation" or not dataset_info.get("site_split_verified"):
        raise SystemExit("Only a site-held-out validation report is accepted; test data cannot calibrate thresholds.")
    if any(value < 0 or value > 1 for value in args.thresholds):
        raise SystemExit("Each threshold must be in [0, 1].")
    root = args.dataset.resolve()
    samples, loaded_info = load_yolo_dataset(
        root / "images" / "val", root / "labels" / "val",
        manifest_path=root / "evaluation_val_manifest.json",
        split="validation", require_site_holdout=True,
    )
    if loaded_info.get("site_ids") != dataset_info.get("site_ids"):
        raise SystemExit("Validation report station IDs do not match the supplied dataset.")
    predictions = source.get("predictions")
    if not isinstance(predictions, dict):
        raise SystemExit("Validation report does not contain saved predictions.")

    rows = []
    for threshold in args.thresholds:
        result = compute_detection_metrics(
            samples, predictions, {0: "pv_panel"}, confidence_threshold=threshold
        )
        rows.append({"confidence_threshold": threshold, "metrics": result["metrics"]})
    checkpoint = source.get("model", {})
    output = {
        "model": {"checkpoint": checkpoint.get("checkpoint"), "sha256": checkpoint.get("sha256")},
        "source_validation_report_sha256": hashlib.sha256(args.validation_report.read_bytes()).hexdigest(),
        "dataset": loaded_info,
        "policy": "Validation-only threshold calibration from frozen saved predictions; no weights changed.",
        "thresholds": rows,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(args.output.resolve()), "site_ids": loaded_info.get("site_ids"),
                      "thresholds": rows}, indent=2))


if __name__ == "__main__":
    main()

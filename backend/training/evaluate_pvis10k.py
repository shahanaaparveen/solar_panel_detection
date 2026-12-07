"""Run site-held-out PVIS validation or test evaluation with a frozen checkpoint."""
from __future__ import annotations

import argparse
import json
import statistics
import time
from pathlib import Path

from backend.evaluation.detection_metrics import compute_detection_metrics
from backend.evaluation.dataset_loader import load_yolo_dataset


def _resolve_device(requested: str) -> str:
    if requested != "auto":
        return requested
    try:
        import torch
        return "0" if torch.cuda.is_available() else "cpu"
    except ImportError:
        return "cpu"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", required=True, type=Path)
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--split", required=True, choices=("val", "test"))
    parser.add_argument("--confidence", type=float, default=0.25)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=4)
    parser.add_argument("--device", default="auto", help="Inference device ('auto', '0', 'cpu')")
    parser.add_argument("--iou", type=float, default=0.7, help="NMS IoU threshold")
    parser.add_argument("--max-det", type=int, default=1500, help="Maximum detections per image")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if not args.checkpoint.is_file():
        raise SystemExit(f"Checkpoint is missing: {args.checkpoint}")
    root = args.dataset.resolve()
    split = "validation" if args.split == "val" else "test"
    manifest = root / f"evaluation_{args.split}_manifest.json"
    samples, dataset_info = load_yolo_dataset(root / "images" / args.split,
        root / "labels" / args.split, manifest_path=manifest, split=split,
        require_site_holdout=True)
    from ultralytics import YOLO
    model = YOLO(str(args.checkpoint.resolve()))
    if not 0 <= args.confidence <= 1:
        raise SystemExit("Confidence must be within [0, 1]")
    if args.batch < 1:
        raise SystemExit("Batch size must be positive")
    if args.max_det < 1:
        raise SystemExit("max-det must be positive")
    if not 0 < args.iou <= 1:
        raise SystemExit("iou must be within (0, 1]")
    device = _resolve_device(args.device)
    predictions, durations = {}, []
    image_id_by_path = {str(sample["image_path"].resolve()): sample["image_id"] for sample in samples}
    for offset in range(0, len(samples), args.batch):
        batch_samples = samples[offset:offset + args.batch]
        started = time.perf_counter()
        results = model.predict(source=[str(sample["image_path"]) for sample in batch_samples],
                               imgsz=args.imgsz, conf=0.001, iou=args.iou, max_det=args.max_det,
                               device=device, verbose=False, batch=args.batch)
        elapsed_per_image = (time.perf_counter() - started) * 1000 / max(1, len(results))
        for result in results:
            image_id = image_id_by_path[str(Path(result.path).resolve())]
            durations.append(elapsed_per_image)
            boxes = []
            if result.boxes is not None:
                for box in result.boxes:
                    xyxy = [float(v) for v in box.xyxy[0].tolist()]
                    boxes.append({"bbox": xyxy, "confidence": float(box.conf[0]),
                                  "class_id": int(box.cls[0])})
            predictions[image_id] = boxes
    metrics = compute_detection_metrics(samples, predictions, {0: "pv_panel"},
                                        confidence_threshold=args.confidence)
    confidence_sweep = None
    if args.split == "val":
        confidence_sweep = []
        for threshold in (0.10, 0.15, 0.20, 0.22, 0.25, 0.30, 0.40, 0.50):
            row = compute_detection_metrics(samples, predictions, {0: "pv_panel"},
                                            confidence_threshold=threshold)
            confidence_sweep.append({"confidence_threshold": threshold,
                                     "metrics": row["metrics"]})
    checkpoint_hash = __import__("hashlib").sha256(args.checkpoint.read_bytes()).hexdigest()
    report = {"model": {"checkpoint": str(args.checkpoint.resolve()), "sha256": checkpoint_hash,
                        "architecture": "checkpoint architecture from Ultralytics metadata"},
              "dataset": dataset_info, "image_count": len(samples),
              "inference": {"device": device, "imgsz": args.imgsz, "batch": args.batch,
                            "candidate_confidence": 0.001,
                            "nms_iou": args.iou, "max_det": args.max_det,
                            "operating_confidence": args.confidence,
                            "latency_ms_per_image_mean": statistics.mean(durations),
                            "latency_ms_per_image_p50": statistics.median(durations),
                            "latency_ms_per_image_p95": sorted(durations)[max(0, int(0.95 * len(durations)) - 1)]},
              "detection_metrics": metrics,
              "validation_confidence_sweep": confidence_sweep,
              "predictions": predictions,
              "threshold_policy": ("Selected on validation before this test run" if args.split == "test"
                                   else "Validation-only sweep output; no test data loaded")}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"status": metrics["status"], "split": dataset_info["split"],
                      "site_split_verified": dataset_info["site_split_verified"],
                      "image_count": len(samples), "metrics": metrics["metrics"],
                      "latency": report["inference"], "output": str(args.output.resolve())}, indent=2))


if __name__ == "__main__":
    main()

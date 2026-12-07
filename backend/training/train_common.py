"""Shared, provenance-checked Ultralytics YOLO training command."""
import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

def _load_group_manifest(path: Path):
    data = json.loads(path.read_text(encoding="utf-8"))
    version = data.get("dataset_version")
    splits = data.get("splits") or {}
    if not version or not all(splits.get(name) for name in ("train", "val", "test")):
        raise ValueError("Split manifest must include dataset_version and non-empty train, val, and test lists")

    groups = {}
    for split_name in ("train", "val", "test"):
        split_groups = set()
        for item in splits[split_name]:
            if not isinstance(item, dict) or not item.get("image") or not item.get("group_id"):
                raise ValueError(f"Every {split_name} item must include image and group_id")
            split_groups.add(str(item["group_id"]))
        groups[split_name] = split_groups
    for left, right in (("train", "val"), ("train", "test"), ("val", "test")):
        overlap = groups[left] & groups[right]
        if overlap:
            raise ValueError(f"Group leakage between {left} and {right}: {sorted(overlap)[:5]}")
    return data


def run_training(role: str, description: str, argv=None):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--data", required=True, type=Path, help="Ultralytics data.yaml")
    parser.add_argument("--split-manifest", required=True, type=Path,
                        help="JSON provenance manifest with disjoint train/val/test group IDs")
    parser.add_argument("--pretrained", required=True, help="Verified pretrained weights path or approved model identifier")
    parser.add_argument("--task", choices=("detect", "segment"), default="detect")
    parser.add_argument("--imgsz", type=int, default=1024)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--optimizer", default="auto")
    parser.add_argument("--lr0", type=float, default=0.01)
    parser.add_argument("--cos-lr", action=argparse.BooleanOptionalAction, default=True,
                        help="Use cosine learning rate schedule")
    parser.add_argument("--amp", action=argparse.BooleanOptionalAction, default=True,
                        help="Use automatic mixed precision (FP16) on GPU")
    parser.add_argument("--close-mosaic", type=int, default=10,
                        help="Disable mosaic augmentation for final N epochs")
    parser.add_argument("--max-det", type=int, default=1500,
                        help="Maximum detections per image during validation")
    parser.add_argument("--cache", default="false", choices=("false", "ram", "disk"),
                        help="Dataset image caching strategy")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--device", default="")
    parser.add_argument("--project", type=Path, default=Path("training/runs"))
    parser.add_argument("--name", default=role)
    parser.add_argument("--patience", type=int, default=30)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args(argv)

    data_path = args.data.resolve()
    split_path = args.split_manifest.resolve()
    if not data_path.is_file() or not split_path.is_file():
        raise SystemExit("Training blocked: provide an existing data.yaml and group split manifest.")
    try:
        import yaml
    except ImportError as exc:
        raise SystemExit("Training blocked: install PyYAML with backend/requirements.txt.") from exc
    dataset = yaml.safe_load(data_path.read_text(encoding="utf-8")) or {}
    names = dataset.get("names")
    if isinstance(names, dict):
        class_names = [str(names[key]) for key in sorted(names, key=lambda value: int(value))]
    elif isinstance(names, list):
        class_names = [str(name) for name in names]
    else:
        raise SystemExit("data.yaml must define ordered class names as a list or integer-keyed mapping.")
    if not class_names or not dataset.get("train") or not dataset.get("val"):
        raise SystemExit("data.yaml must define non-empty train, val, and names fields.")
    split_manifest = _load_group_manifest(split_path)
    try:
        from ultralytics import YOLO
    except ImportError as exc:
        raise SystemExit("Training blocked: install backend/requirements.txt with Ultralytics available.") from exc

    # Training sees only train/val through data.yaml. The held-out test split is never passed to model.train.
    augmentation = {
        "fliplr": 0.5, "flipud": 0.0, "degrees": 0.0, "translate": 0.1,
        "scale": 0.5, "shear": 0.0, "perspective": 0.0,
        "hsv_h": 0.0 if "thermal" in role else 0.015,
        "hsv_s": 0.0 if "thermal" in role else 0.4,
        "hsv_v": 0.0 if "thermal" in role else 0.4,
    }
    cache_arg = False if args.cache == "false" else args.cache
    model = YOLO(args.pretrained)
    started = time.perf_counter()
    result = model.train(
        data=str(data_path), imgsz=args.imgsz, batch=args.batch, epochs=args.epochs,
        optimizer=args.optimizer, lr0=args.lr0, cos_lr=args.cos_lr, amp=args.amp,
        close_mosaic=args.close_mosaic, max_det=args.max_det, cache=cache_arg,
        seed=args.seed, device=args.device or None, project=str(args.project),
        name=args.name, patience=args.patience, workers=args.workers,
        task=args.task, plots=True, **augmentation,
    )
    duration_seconds = time.perf_counter() - started
    trainer = getattr(model, "trainer", None)
    save_dir = Path(getattr(trainer, "save_dir", args.project / args.name)).resolve()
    save_dir.mkdir(parents=True, exist_ok=True)
    metrics = getattr(result, "results_dict", None) or (result if isinstance(result, dict) else {})
    try:
        import ultralytics
        ultralytics_version = ultralytics.__version__
    except (ImportError, AttributeError):
        ultralytics_version = "unknown"
    metadata = {
        "role": role,
        "task": args.task,
        "ultralytics_version": ultralytics_version,
        "dataset_version": split_manifest["dataset_version"],
        "data_yaml": str(data_path),
        "split_manifest": str(split_path),
        "split_group_counts": {name: len({str(row["group_id"]) for row in split_manifest["splits"][name]})
                               for name in ("train", "val", "test")},
        "class_names": class_names,
        "pretrained_source": args.pretrained,
        "parameters": {"imgsz": args.imgsz, "batch": args.batch, "epochs": args.epochs,
                       "optimizer": args.optimizer, "lr0": args.lr0, "cos_lr": args.cos_lr,
                       "amp": args.amp, "close_mosaic": args.close_mosaic,
                       "max_det": args.max_det, "cache": args.cache, "seed": args.seed,
                       "device": args.device or "auto", "patience": args.patience,
                       "workers": args.workers, "augmentation": augmentation},
        "validation_metrics": {str(key): float(value) for key, value in metrics.items()
                               if isinstance(value, (int, float))},
        "test_evaluation": "NOT_RUN; held-out test split must be evaluated after model selection",
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "training_duration_seconds": round(duration_seconds, 3),
        "best_checkpoint": str(save_dir / "weights" / "best.pt"),
    }
    (save_dir / "solar_inspect_training_run.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8")
    print(f"Training run saved to {save_dir}; held-out test split was not evaluated.")


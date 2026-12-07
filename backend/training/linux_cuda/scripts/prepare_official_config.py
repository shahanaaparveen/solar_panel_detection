#!/usr/bin/env python3
"""Derive a path-checked, test-disabled config from the pinned upstream config."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from mmengine.config import Config

STATIONS = ("009", "010", "012", "016", "017", "018", "019", "020", "021", "029", "033", "034")
INITIALIZATION_SHA256 = "0676ba61b6795bbe1773cffd859882e5e297624d384b6993f7c9e683e722fb8a"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def prepare(source: Path, data_root: Path, output: Path, initialization_checkpoint: Path) -> dict:
    source = source.resolve(strict=True)
    data_root = data_root.resolve(strict=True)
    initialization_checkpoint = initialization_checkpoint.resolve(strict=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite derived config: {output}")

    cfg = Config.fromfile(str(source))
    observed_initialization_sha256 = sha256(initialization_checkpoint)
    if observed_initialization_sha256 != INITIALIZATION_SHA256:
        raise ValueError("ResNet-50 initialization SHA-256 does not match the recorded upstream artifact")
    cfg.model.backbone.init_cfg.checkpoint = str(initialization_checkpoint)
    train = cfg.train_dataloader.dataset
    if train.type != "ConcatDataset" or len(train.datasets) != len(STATIONS):
        raise ValueError("Upstream config must define one ConcatDataset with twelve station datasets")
    observed = []
    for dataset, station in zip(train.datasets, STATIONS):
        expected_ann = data_root / "train-crop" / station / "instances.json"
        expected_images = data_root / "train-crop" / station / "images"
        if not expected_ann.is_file() or not expected_images.is_dir():
            raise FileNotFoundError(f"Prepared training crop missing for station {station}: {expected_ann}")
        dataset.data_root = str(data_root) + "/"
        if dataset.ann_file != f"train-crop/{station}/instances.json":
            raise ValueError(f"Unexpected annotation path in upstream config for {station}: {dataset.ann_file}")
        if dataset.data_prefix.img != f"train-crop/{station}/images":
            raise ValueError(f"Unexpected image path in upstream config for {station}: {dataset.data_prefix.img}")
        observed.append({"station": station, "ann_file": str(expected_ann), "image_dir": str(expected_images)})

    # Final fixed-epoch training must never load/evaluate sealed test stations.
    cfg.val_dataloader = None
    cfg.val_evaluator = None
    cfg.val_cfg = None
    cfg.test_dataloader = None
    cfg.test_evaluator = None
    cfg.dump(str(output))
    return {
        "source_config": str(source),
        "source_config_sha256": sha256(source),
        "initialization_checkpoint": str(initialization_checkpoint),
        "initialization_checkpoint_sha256": observed_initialization_sha256,
        "derived_config": str(output.resolve()),
        "derived_config_sha256": sha256(output),
        "data_root": str(data_root),
        "training_stations": list(STATIONS),
        "datasets": observed,
        "val_dataloader": None,
        "test_dataloader": None,
        "test_evaluator": None,
        "sealed_test_data_access": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-config", type=Path, required=True)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--initialization-checkpoint", type=Path, required=True)
    parser.add_argument("--output-config", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    result = prepare(args.source_config, args.data_root, args.output_config,
                     args.initialization_checkpoint)
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    with args.manifest.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

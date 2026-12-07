#!/usr/bin/env python3
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import torch


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--minimum-gpus", type=int, default=2)
    parser.add_argument("--require-dataset", action="store_true",
                        help="Require all twelve prepared train-crop station datasets")
    args = parser.parse_args()
    report = {
        "python": sys.version.split()[0], "torch": torch.__version__,
        "torch_cuda": torch.version.cuda, "cuda_available": torch.cuda.is_available(),
        "device_count": torch.cuda.device_count(), "nvcc": shutil.which("nvcc"),
        "devices": [], "mmdet_import": "NOT_CHECKED", "mmcv_import": "NOT_CHECKED",
        "dataset_root": os.environ.get("PVIS_DATA_ROOT"), "dataset_stations": [],
    }
    try:
        import mmcv
        import mmdet
        import mmengine
        report["mmcv_import"] = getattr(mmcv, "__version__", "IMPORT_OK")
        report["mmdet_import"] = getattr(mmdet, "__version__", "IMPORT_OK")
        report["mmengine_import"] = getattr(mmengine, "__version__", "IMPORT_OK")
    except Exception as exc:
        report["framework_import_error"] = f"{type(exc).__name__}:{exc}"
    if torch.cuda.is_available():
        for index in range(torch.cuda.device_count()):
            props = torch.cuda.get_device_properties(index)
            report["devices"].append({"index": index, "name": props.name,
                                       "total_memory_bytes": props.total_memory})
        try:
            from mmcv.ops import nms  # noqa: F401
            report["mmcv_cuda_ops"] = "IMPORT_OK"
        except Exception as exc:
            report["mmcv_cuda_ops"] = f"FAILED:{type(exc).__name__}:{exc}"
    else:
        report["mmcv_cuda_ops"] = "NOT_CHECKED_NO_CUDA"
    if report["nvcc"]:
        report["nvcc_version"] = subprocess.run(["nvcc", "--version"], capture_output=True,
                                                  text=True, check=False).stdout.strip().splitlines()[-1]
    if args.require_dataset:
        root = Path(report["dataset_root"] or "")
        stations = ("009", "010", "012", "016", "017", "018", "019", "020", "021", "029", "033", "034")
        report["dataset_stations"] = [station for station in stations
                                      if (root / "train-crop" / station / "instances.json").is_file()
                                      and (root / "train-crop" / station / "images").is_dir()]
    print(json.dumps(report, indent=2))
    if not torch.cuda.is_available() or torch.cuda.device_count() < args.minimum_gpus:
        raise SystemExit(f"GPU preflight failed: need at least {args.minimum_gpus} CUDA GPU(s).")
    if report["mmcv_cuda_ops"] != "IMPORT_OK":
        raise SystemExit("GPU preflight failed: MMCV compiled operators are unavailable.")
    if report["mmdet_import"] == "NOT_CHECKED":
        raise SystemExit("GPU preflight failed: MMDetection/MMCV/MMEngine imports are unavailable.")
    if args.require_dataset and len(report["dataset_stations"]) != 12:
        raise SystemExit("GPU preflight failed: all twelve prepared training crop stations are required.")


if __name__ == "__main__":
    main()

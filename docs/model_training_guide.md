# Solar Inspect model training guide

This guide describes the role-specific training entry points and current Phase 3 pilot. A small licensed, audited PVIS-10K subset was trained and evaluated for RGB panel detection in an isolated CPU environment; results are in [model_evaluation_report.md](model_evaluation_report.md). There are still no compatible labeled datasets for RGB defect detection or thermal defect detection, and the backend application environment remains separate from the ML training environment.

## Before training

1. Obtain the actual role-specific images and annotations with source/license and site/flight/inspection IDs.
2. Create immutable train/validation/test manifests with disjoint capture groups.
3. Audit labels, class IDs, decode health, duplicates, image sizes, object sizes and leakage. See [dataset_quality_report.md](dataset_quality_report.md).
4. Confirm the ordered class list and modality from the dataset owner. Do not assume the thermal role has one class or that it uses RGB/grayscale until its training source proves it.
5. Install PyTorch/Ultralytics in a dedicated training environment, not the API's environment. On the current host the verified setup is Python 3.11.15, PyTorch 2.11.0+cpu, torchvision 0.26.0+cpu and Ultralytics 8.4.222; CUDA is unavailable. A frozen package list is stored outside Git at `D:\SolarInspectTraining\requirements-lock.txt`.
6. Record OS, Python, package versions, CPU/GPU, driver/runtime, random seed, code revision, pretrained source, exact CLI, configuration and artifact hashes.

`backend/training/train_common.py` validates the dataset YAML and ensures group IDs do not overlap. It passes training/validation data to Ultralytics and does not use the test split for training. Review the script and dataset manifest against actual data before running; group checks cannot establish that the supplied IDs are truthful.

Current CPU host: Windows 11, 13th Gen Intel Core i5-13500H, 15.73 GiB RAM, Intel Iris Xe, `torch.cuda.is_available() == False`. The model experiments and reports are under `D:\SolarInspectTraining`; dataset downloads and prepared images are under `D:\SolarInspectData\phase3_2026-11-30`. The API virtual environment was not modified for ML training.

## Train candidates

From `backend/`, after dependencies and dataset artifacts are ready. The current pilot invocation is documented in [backend/training/README.md](../backend/training/README.md); its data is under `D:\SolarInspectData\phase3_2026-11-30\prepared\pvis10k_pilot_v2`.

```powershell
python -m training.train_panel_detection --data ..\datasets\panel_detection\v1\data.yaml --split-manifest ..\datasets\panel_detection\v1\split_manifest.json --pretrained yolo26s.pt --name panel_v1
python -m training.train_rgb_defects --data ..\datasets\rgb_defects\v1\data.yaml --split-manifest ..\datasets\rgb_defects\v1\split_manifest.json --pretrained yolo26s.pt --name rgb_v1
python -m training.train_thermal_defects --data ..\datasets\thermal_defects\v1\data.yaml --split-manifest ..\datasets\thermal_defects\v1\split_manifest.json --pretrained yolo26s.pt --imgsz 640 --name thermal_v1
```

The pretrained model identifier above is an example input to the existing scripts, not evidence that the weights are installed, compatible or suitable for these tasks. Select a model family/size only after a measured baseline and review of task, license, framework support, training domain and hardware.

Run each experiment with a unique run name and immutable configuration. Compare validation precision, recall, F1, AP50 and AP50:95 per class, plus false positives, false negatives and latency. Keep train curves and example errors. Do not select a candidate from test metrics.

## Candidate acceptance and evaluation

1. Select confidence threshold on validation data only. The existing calibration sweep defaults to `0.10, 0.15, 0.20, 0.22, 0.25, 0.30, 0.40, 0.50`; it reports precision, recall, F1, FP/FN counts and per-class values, but does not choose a threshold. NMS IoU, evaluation IoU, tile merge IoU and cross-image deduplication thresholds remain distinct settings.
2. Freeze the candidate checkpoint, class mapping, preprocessing and SHA-256.
3. Create and review a complete role manifest.
4. Run role-specific real-image smoke tests.
5. Evaluate exactly once on the untouched, group-held-out test split and save predictions, metrics, PR curves, confusion matrix, and FP/FN examples.
6. Compare candidate and baseline by role, version, dataset and split. Report sample counts and hardware.
7. Update the registry only after checkpoint, manifest, role, classes and preprocessing verify together.

The exact file layout and required manifest contract are in [model_asset_onboarding.md](model_asset_onboarding.md). The current run status is in [model_evaluation_report.md](model_evaluation_report.md) and [model_comparison_report.md](model_comparison_report.md).

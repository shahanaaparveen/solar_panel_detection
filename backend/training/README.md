# Reproducible YOLO training entry points

These entry points train the three detection roles, but do not ship weights. The available public data currently supports only an experimental RGB panel-detection pilot; see `docs/phase3_dataset_acquisition.md` and `docs/dataset_quality_report.md`. The training command requires an Ultralytics dataset YAML and a provenance manifest that verifies non-overlapping site/flight/inspection group IDs across train, validation, and held-out test. `model.train()` receives the YAML's train and validation paths; the test split is not opened by this script.

Use a separate Python environment for training. Do not install machine-learning packages into the API's virtual environment. Record the exact Python, PyTorch, torchvision, Ultralytics, device and dependency versions with each run.

For the audited PVIS subset, prepare the dataset outside the checkout with `prepare_pvis10k.py` as documented in `docs/phase3_dataset_acquisition.md`. Example CPU pilot command from `backend/`:

```powershell
& 'D:\SolarInspectTraining\venv\Scripts\python.exe' -m training.train_panel_detection `
  --data 'D:\SolarInspectData\phase3_2026-11-30\prepared\pvis10k_pilot_v2\data.yaml' `
  --split-manifest 'D:\SolarInspectData\phase3_2026-11-30\prepared\pvis10k_pilot_v2\split_manifest.json' `
  --pretrained yolo11n.pt --imgsz 640 --batch 2 --epochs 10 --workers 0 `
  --device cpu --project 'D:\SolarInspectTraining\runs' --name pvis10k_panel_cpu_v1
```

The command above is a reproducible pilot configuration, not a production recipe. The pretrained COCO weights provide initialization only; the PVIS data supplies the solar-panel labels. The held-out test data remains untouched until the checkpoint and operating threshold are frozen.

## Dataset inputs

The YAML must define `path`, `train`, `val`, and ordered `names` in standard Ultralytics format. Create a companion JSON manifest, for example:

```json
{
  "dataset_version": "solar-site-2026-01-v1",
  "splits": {
    "train": [{"image": "images/train/a.jpg", "group_id": "flight-001"}],
    "val": [{"image": "images/val/b.jpg", "group_id": "flight-002"}],
    "test": [{"image": "images/test/c.jpg", "group_id": "flight-003"}]
  }
}
```

Use real group IDs and include every image from each split in the manifest. The script checks that group IDs do not overlap. Dataset label validation (matching image/label paths, IDs, and normalized coordinates) should be completed before training. Keep all image and annotation files immutable under the dataset version.

## Run

From `backend/`, with the project virtual environment active:

```powershell
python -m training.train_panel_detection --data DATASET/data.yaml --split-manifest DATASET/split_manifest.json --pretrained yolo26s.pt --name panel_v1
python -m training.train_rgb_defects --data DATASET/data.yaml --split-manifest DATASET/split_manifest.json --pretrained yolo26s.pt --name rgb_v1
python -m training.train_thermal_defects --data DATASET/data.yaml --split-manifest DATASET/split_manifest.json --pretrained yolo26s.pt --imgsz 640 --name thermal_v1
```

Adjust model family/size, image size, batch, epochs, optimizer, learning rate, seed, device, and patience based on a versioned experiment plan. The scripts save the Ultralytics run artifacts and `solar_inspect_training_run.json` with dataset version, class mapping, parameters, augmentation settings, validation metrics, runtime, and checkpoint path. YOLO result artifacts include training curves and validation plots when supported by the installed version.

Training does not create a trusted deployment manifest and does not evaluate the held-out test. Verify the best checkpoint/hash and manifest, choose the confidence threshold on validation only, then run the independent evaluator once after freezing the model. See `backend/evaluation/README.md`.

RGB uses restrained geometric/color augmentation. Thermal color augmentation is disabled to avoid inventing thermal color patterns; actual thermal preprocessing and radiometric preservation still depend on the dataset/model contract. Review generated augmentations visually before approving a run.

## PVIS-10K official archive acquisition

`resume_pvis10k_download.py` resumes publisher-sized byte ranges and assembles an archive only after publisher SHA-256 and ZIP CRC pass. It selects only the requested official split and rejects cross-split station IDs. Complete content verification and extraction are a separate step using `verify_pvis10k_archives.py`. Do not run two downloader processes against the same split/root at the same time.

Training archives must use a separate download root from held-out test archives. Example for a missing official training subset:

```powershell
& 'D:\SolarInspectTraining\venv\Scripts\python.exe' backend\training\resume_pvis10k_download.py `
  --publisher-manifest 'D:\SolarInspectData\phase3_2026-11-30\pvis_10k_v1\archive_manifest.csv' `
  --split train `
  --stations 010 012 016 017 019 020 021 029 034 `
  --download-root 'D:\SolarInspectData\phase7_2026-12-01\official_train'
```

Keep the publisher source root and the test archive/extraction root read-only during training acquisition. After every archive finishes, compare its checksum and contents to the publisher manifest and preserve per-file source provenance before preparing station-disjoint polygon crops. Training completion does not itself make data segmentation-ready.

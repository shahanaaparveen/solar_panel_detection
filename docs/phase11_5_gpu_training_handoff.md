# Phase 11.5 GPU training handoff

## Host state

The separate training environment reports PyTorch 2.11.0+cpu, `torch.version.cuda=None`, `torch.cuda.is_available()==False`, and zero CUDA devices. `nvidia-smi` is unavailable. `mmengine`, `mmcv` and `mmdet` are absent from this venv. Hardware metadata records Intel Core i5-13500H and Intel Iris Xe only. This host cannot validate compiled CUDA operators or execute the full official run.

## Prepared environment

`backend/training/linux_cuda/` contains a separate Dockerfile, compose configuration, core pins, GPU preflight, config preparation, training wrapper and evaluation wrapper. The reference supervised stack follows publisher records: Python 3.9.23; PyTorch 2.8.0+cu128 / torchvision 0.23.0+cu128; MMEngine 0.10.7; MMDetection 3.2.0; MMCV 2.1.0 built with compiled ops; system CUDA Toolkit 12.6. The requirements file pins only direct core packages, not the entire transitive dependency graph. CUDA/torch/MMCV build and runtime compatibility has not been tested.

The training wrapper requires at least two GPUs, all twelve crop station `instances.json` files and directories, the official checkout, a fresh output path, and the SHA-verified ResNet initializer before launching. Before any training, add final release/audit verification as a preflight condition: directory presence alone is not dataset certification. Do not provision paid infrastructure without explicit authorization.

The wrapper's current derived config is the official all-twelve fixed final fit with validation disabled. It must not be used to claim validation metrics. If the first genuine run is intended to produce development metrics, prepare a separate derived config from the frozen fit/validation manifest (fit 009/018; validate 033) and ensure no crop from 033 is in the train loader. Disclose 033's prior YOLO threshold-exploration use. The official all-twelve training command is for a later final fit; keep all nine held-out test stations sealed until development/model selection is complete.

After dataset release and a compatible GPU host are available, set Compose mounts `PVIS_DATA_ROOT` (the root containing `train-crop/`), `CHECKPOINT_ROOT`, `PVDATASET_ROOT`, and `OUTPUT_ROOT`, and choose a unique fresh `TRAIN_OUTPUT_DIR` below the external output root. Current local candidates are `D:\SolarInspectData\phase11_2026-12-03\official_crops_v2`, `D:\SolarInspectTraining\checkpoints`, `D:\SolarInspectTraining\repos\PVDataset`, and `D:\SolarInspectTraining\runs`, respectively. Mount dataset, checkpoints and upstream source read-only; leave only the run output writable. Then build and preflight before launching:

```bash
cd backend/training/linux_cuda
docker compose build
docker compose run --rm pvis-segmentation gpu-check --minimum-gpus 2 --require-dataset
docker compose run --rm pvis-segmentation train-mask-rcnn
```

The first successful handoff must additionally verify `torch.cuda`, `nvidia-smi`, MMCV `nms`/compiled ops, MMDetection imports, one COCO dataloader batch and source/config/checkpoint hashes. Preserve environment lock, logs, derived-config manifest, dataset/lineage/split hashes, final `epoch_10.pth` and SHA-256. None of those training artifacts currently exists.

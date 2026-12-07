# Phase 11.3 GPU training handoff

## Status

Training is **BLOCKED**. The Windows training venv reports PyTorch `2.11.0+cpu`, CUDA build `None`, `torch.cuda.is_available() == False`, zero devices; `nvidia-smi` is unavailable. MMEngine, MMCV and MMDetection are not installed in that venv. No paid compute was created. No segmentation training, checkpoint, predictions or accuracy metrics exist.

## Frozen inputs / hashes

- PVIS-10K source split v1: `3a9d81aec274132226651c5a31141ffe627bbb9f553f3a8671c9de88cfe65c87`.
- Hash-enriched source manifest v3: `f57c6965e0d791571672969c7cd6c62f0d3b231168c09cd0723fa4195e0ce47e`.
- Official config SHA-256: `3776a1b9f889841a3edac452eb601e94cc3455633a65dac5495cfef69edd9238`.
- Verified ResNet-50 ImageNet-1K V1 initialization SHA-256: `0676ba61b6795bbe1773cffd859882e5e297624d384b6993f7c9e683e722fb8a`.
- Crop lineage manifest and certified dataset release: not yet generated; all twelve station audits have not passed.
- PVDataset revision: `dcc12f74240eedfca02ce928e36467e36540873a`.

The separate scaffold is `backend/training/linux_cuda/`. Its direct pins are Python 3.9.23, PyTorch 2.8.0+cu128, torchvision 0.23.0+cu128, MMEngine 0.10.7, MMCV 2.1.0 source-built with CUDA ops, MMDetection 3.2.0, CUDA Toolkit 12.6. The requirements file is not a complete transitive lock. The CUDA toolchain/PyTorch pairing requires build and operator verification on the compatible Linux host. No training dependency was installed into FastAPI's environment.

## Command after data certification and compatible host

Configure external `.env` mounts for `PVIS_DATA_ROOT`, `CHECKPOINT_ROOT`, `PVDATASET_ROOT`, `OUTPUT_ROOT`, and a fresh `TRAIN_OUTPUT_DIR` under `/outputs`.

```bash
cd backend/training/linux_cuda
docker compose build
docker compose run --rm pvis-segmentation gpu-check --minimum-gpus 2 --require-dataset
docker compose run --rm pvis-segmentation train-mask-rcnn
```

The training wrapper verifies all twelve crop trees, GPU count, framework imports, MMCV ops, pretrained file hash, nested dataset paths and fresh output directory before invoking the official two-GPU runner. Full runtime validation is not claimed until this exact environment succeeds. Preserve logs, derived-config manifest and checkpoint SHA-256 from the eventual run.

# Phase 11.1 GPU training handoff

## Current gate

The current Windows host has no NVIDIA GPU, `nvidia-smi` is unavailable, and the application Python environment does not provide a CUDA-ready training stack. Do not train here. No segmentation checkpoint, predictions or accuracy metrics exist. No paid compute was provisioned.

## Upstream baseline

Pinned PVDataset revision: `dcc12f74240eedfca02ce928e36467e36540873a`. Official config SHA-256: `3776a1b9f889841a3edac452eb601e94cc3455633a65dac5495cfef69edd9238`. The config is Mask R-CNN R50-FPN, one `pv_panel` class, COCO polygon masks, batch size 8 per GPU, SGD lr 0.02 / momentum 0.9 / weight decay 0.0001, ten epochs, linear warmup then milestones 6/8, and torchvision ResNet-50 initialization. The final fit uses all twelve training stations, no validation loop or test evaluation. The official reference reports Python 3.9.23, PyTorch 2.8.0+cu128, MMEngine 0.10.7, MMCV 2.1.0 with compiled ops, MMDetection 3.2.0, CUDA Toolkit 12.6, and two A800 80 GB GPUs. These are recorded upstream settings, not universal minimum hardware.

## Path safety

Upstream `pv_concat_instance.py` constructs twelve nested dataset dicts with `data_root='./data/'`; overriding a single root later is unsafe. The scaffold now derives a new config at run time, rewrites and checks each of the twelve nested `data_root` values against `/data/pvis10k`, verifies each crop annotation and image directory, sets validation and test datasets/evaluators to `None`, records source and derived config hashes, and only then calls the official two-GPU distributed runner. It never edits the upstream checkout. This helper must be exercised inside the built MMEngine image before training; the current host cannot validate MMEngine/MMCV CUDA imports.

## Scaffold and commands

Scaffold: `backend/training/linux_cuda/`. It has a Dockerfile, direct-version requirements (not a complete transitive lock), Compose mounts, GPU preflight, and scripts for official training and final-nine evaluation. Preflight checks CUDA device count, MMCV compiled operators, MMEngine/MMCV/MMDetection imports, and (when required) all twelve prepared station crop trees. The derived-config helper validates every annotation/image path and disables validation/test dataloaders for the final fit. Before a real run: finish and independently audit all twelve crops; validate full lineage; provide the approved pretrained initialization artifact and checksum; build on compatible Linux/NVIDIA hardware; run GPU/MMCV operator checks and a dataset/config loader smoke test; freeze the derived config and environment details.

```bash
cd backend/training/linux_cuda
docker compose build
docker compose run --rm pvis-segmentation gpu-check --minimum-gpus 2 --require-dataset
docker compose run --rm pvis-segmentation train-mask-rcnn
```

Set external absolute `PVIS_DATA_ROOT`, `PVDATASET_ROOT`, `CHECKPOINT_ROOT`, and `OUTPUT_ROOT` values in `.env`. Keep data and checkpoints outside Git. Final-nine evaluation is blocked until genuine training finishes and a reviewed final-nine evaluator copy is available. Training, checkpoint verification, independent inference, and application integration remain blocked by hardware and dataset completion.

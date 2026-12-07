# Linux/CUDA training environment readiness

## Host probe

Rechecked Phase 6 in the isolated training environment: Windows 10, Python 3.11.15, PyTorch 2.11.0+cpu, `torch.cuda.is_available()==False`, `torch.version.cuda is None`, no `nvcc`, no `nvidia-smi`. No Linux user WSL distribution or compatible NVIDIA device is available. Do not run supervised training here.

## Recorded upstream core and scaffold

The publisher records Python 3.9.23, PyTorch 2.8.0+cu128, torchvision 0.23.0 (official PyTorch pairing for 2.8.0), MMEngine 0.10.7, MMCV 2.1.0 with compiled ops, MMDetection 3.2.0, system CUDA Toolkit 12.6.85, and two NVIDIA A800 80 GB GPUs. Official PyTorch's previous-version page pairs 2.8.0 with torchvision 0.23.0 and offers the cu128 wheel index. The upstream MMCV guide requires matching the PyTorch/CUDA build and recommends source build when a matching wheel is unavailable; `mmcv-lite` is insufficient.

Scaffold files:

- `backend/training/linux_cuda/Dockerfile`: Python 3.9.23 base, CUDA 12.6 toolkit stage, PyTorch cu128 core, full MMCV source build and MMDetection 3.2.0 source install.
- `requirements-upstream-core.lock`: direct versions recorded by the publisher plus the official PyTorch pairing and locally tested pycocotools version. This is **not a transitive lock**; upstream did not record every dependency/compiler version.
- `docker-compose.yml`: requires explicit mounts for prepared dataset, upstream PVDataset checkout, checkpoints and writable outputs; requests NVIDIA GPUs.
- `scripts/verify_gpu.py`: validates CUDA count and imports `mmcv.ops.nms` before training.
- `scripts/train_official.sh`: refuses fewer than two GPUs and invokes the upstream distributed two-GPU Mask R-CNN recipe.
- `scripts/evaluate_final_nine.sh`: requires a real checkpoint and a reviewed evaluator copy that excludes diagnostic 024.
- `scripts/cpu_audit.sh`: CPU-only probe; it never launches training.

## Commands on a compatible Linux/NVIDIA host

```bash
cd backend/training/linux_cuda
docker compose build
docker compose run --rm pvis-segmentation gpu-check --minimum-gpus 2
docker compose run --rm pvis-segmentation train-mask-rcnn
```

Configure `.env` with absolute external mounts. `PVIS_DATA_ROOT` must contain the official prepared layout including `train-crop/` and `test/`. The exact full transitive lock, Docker build, CUDA operator smoke test, data-loader smoke test, and official training still need verification on the target host. No cloud instance was started and no expense was incurred.

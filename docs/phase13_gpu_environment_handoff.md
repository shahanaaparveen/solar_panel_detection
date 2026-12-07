# Phase 13 Linux/CUDA execution handoff

The existing reproducible scaffold is under `backend/training/linux_cuda/` (Dockerfile, compose file, pinned lock, GPU verifier, official-config preparation, training entrypoint and evaluation wrapper). It is isolated from the FastAPI runtime. Current Windows host verification: Python 3.11.15 in training venv, Torch 2.11.0+cpu, `torch.version.cuda=None`, `torch.cuda.is_available()=False`, device count 0; `mmdet`, `mmengine` and `mmcv` absent and `nvidia-smi` unavailable. GPU compatibility is therefore BLOCKED, not validated.

The Phase 12 handoff pins Linux/Python 3.9, CUDA-enabled PyTorch/torchvision, MMEngine 0.10.7, MMCV 2.1.0 and MMDetection 3.2.0, and builds MMCV against its pinned Torch/CUDA ABI. It requires 2 compatible NVIDIA GPUs for the official 8 images/GPU schedule. Before training: verify a supported Linux host/driver, enough GPU memory/storage, `nvidia-smi`, CUDA/Torch ABI, MMCV custom ops, official config hash, all twelve certified train-crop stations, and `backend/training/linux_cuda/scripts/verify_gpu.py`. Do not install these packages into FastAPI.

No paid infrastructure was provisioned. The Docker build, CUDA operator checks, dataloader and GPU inference remain unrun.

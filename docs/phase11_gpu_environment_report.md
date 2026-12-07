# Phase 11 GPU Environment Report

## Host inspection

| Item | Observed |
|---|---|
| OS | Windows 11 Home Single Language, build 26300 |
| CPU | Intel Core i5-13500H, 12 cores / 16 logical processors |
| RAM | 15.7 GiB installed |
| Graphics | Intel Iris Xe integrated graphics |
| NVIDIA | `nvidia-smi` unavailable; no NVIDIA GPU/driver detected |
| System disk | D: had about 79.3 GiB free at inspection |
| Backend Python | Python 3.14.7 in backend venv; PyTorch not installed |
| Docker | Docker Desktop Linux engine available; NVIDIA runtime advertised, but no host NVIDIA device |

The host cannot execute the intended CUDA Mask R-CNN training. No CPU full-scale training was started. No paid compute was provisioned.

## Official reference and pinned project

The [official PVDataset setup](https://github.com/plzhang1998/PVDataset/blob/main/docs/SETUP.md) records a separate Linux MMDetection environment: Python 3.9.23, PyTorch 2.8.0+cu128, MMDetection 3.2.0, MMCV 2.1.0 with compiled operators, MMEngine 0.10.7, CUDA Toolkit 12.6, and two A800 80 GB GPUs for the reported experiments. These are a reproducibility reference, not universal minima. Do not use MMCV-Lite.

The local PVDataset checkout is clean at `dcc12f74240eedfca02ce928e36467e36540873a`. It is separate from the Solar Inspect backend environment. The official config was inspected, but a compatible Linux/CUDA environment is not installed or verified on this host.

## Handoff checks

On a CUDA Linux runner, install framework versions with compiled MMCV ops, then run the upstream checks before loading the config:

```bash
python -c "import torch, mmdet, mmcv, mmengine; from mmcv.ops import nms; print(torch.__version__, torch.version.cuda, torch.cuda.is_available()); print(mmdet.__version__, mmcv.__version__, mmengine.__version__); print(torch.cuda.get_device_name(0))"
python -m pip check
```

Use the official [SETUP.md](https://github.com/plzhang1998/PVDataset/blob/main/docs/SETUP.md) installation order and MMDetection 3.2.0 instructions. Pin exact packages and image digest in a separate training environment; do not add them to FastAPI requirements. Training remains blocked until CUDA and compiled-op checks pass and dataset preparation is complete.

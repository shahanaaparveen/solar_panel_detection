# Phase 8 Linux/CUDA training environment

**Status: BLOCKED on compatible GPU hardware; Linux/CUDA training container not built.** Recheck on 2026-12-02: Intel Core i5-13500H, 12 cores/16 threads, Intel Iris Xe, PyTorch `2.11.0+cpu`, `torch.cuda.is_available() == False`, zero CUDA devices, no `nvcc`, and no `nvidia-smi`. The separate CPU-only GDAL crop-preprocessing image was built and smoke-checked; that does not validate the CUDA training image.

The upstream experimental reference is Linux, Python 3.9.23, PyTorch 2.8.0+cu128, MMDetection 3.2.0, MMCV 2.1.0 with compiled operators, MMEngine 0.10.7, CUDA Toolkit 12.6.85, and two NVIDIA A800 80 GB GPUs. These are source-reported reference versions, not proof of local compatibility or a minimum for every alternative host. Do not train this workload on the current CPU host or provision paid hardware without authorization.

## Existing reproducible scaffold

`backend/training/linux_cuda/` already contains a separate Linux Dockerfile, Docker Compose mount definitions, exact core pins, upstream MMCV/MMDetection source refs, GPU preflight, train and final-evaluation wrappers. It explicitly builds full MMCV with CUDA ops and never substitutes mmcv-lite. Its dependency pins are not a full transitive lock, Docker image build and GPU checks have not been executed, and the pretrained torchvision ResNet-50 weight provenance/license must be recorded before training.

On a compatible Linux host with Docker/NVIDIA Container Toolkit, after verifying the scripts and mounts, the intended checks are:

```bash
docker compose -f backend/training/linux_cuda/docker-compose.yml build
docker compose -f backend/training/linux_cuda/docker-compose.yml run --rm trainer /opt/solar-inspect-scripts/verify_gpu.py
docker compose -f backend/training/linux_cuda/docker-compose.yml run --rm trainer bash -lc 'python -c "import torch,mmdet,mmcv,mmengine; from mmcv.ops import nms; print(torch.__version__,mmdet.__version__,mmcv.__version__,mmengine.__version__,torch.cuda.get_device_name(0))"'
```

Then verify dataset and output mounts and run the wrapper's smoke test before the official ten-epoch job. Do not install these packages into the FastAPI environment. All outputs/checkpoints should use a fresh external output directory.

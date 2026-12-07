# Phase 8 GPU training handoff

**Status: CONFIGURATION PREPARED; GPU execution BLOCKED on current host.** Current Windows host has Intel i5-13500H/16 logical CPUs, Intel Iris Xe, PyTorch `2.11.0+cpu`, zero CUDA devices and no `nvcc`/`nvidia-smi`. The official reference setup is Linux, Python 3.9.23, PyTorch 2.8.0+cu128, MMDetection 3.2.0, full MMCV 2.1.0 compiled with operators, MMEngine 0.10.7, CUDA Toolkit 12.6.85 and two A800 80 GB GPUs. Do not run full training on CPU or provision paid GPU resources without authorization.

The isolated environment scaffold is `backend/training/linux_cuda/`. It builds full MMCV v2.1.0 and MMDetection v3.2.0, has pinned core Python packages and a GPU/operator preflight; these are not a complete lockfile and the Docker image has not been built. Compatibility caveat: the scaffold compiles MMCV with CUDA 12.6.3 but installs PyTorch `+cu128`; [MMDetection 3.2.0 setup guidance](https://mmdetection.readthedocs.io/en/v3.2.0/get_started.html) says the full toolkit should match PyTorch's CUDA version when compiling MMCV. The upstream PVIS paper setup records this 12.6/12.8 pair, but it has not been validated in this scaffold; run a full compile and `mmcv.ops.nms` check or align CUDA to 12.8 and record the deviation. The application/FastAPI environment remains separate. The pre-trained ResNet-50 initialization must have its resolved artifact URL, checksum and license recorded for the run.

## Linux host setup

Mount a fully verified, extracted training data root at `$PVIS_DATA_ROOT`, with all twelve original station trees and the official polygon crop trees under `train-crop/<station>`. Mount the pinned PVDataset checkout at `$PVDATASET_ROOT`. Select writable `$OUTPUT_ROOT` outside the dataset/Git trees and a read-only `$CHECKPOINT_ROOT` for any approved initialization weights. The Compose entrypoint links `/data/pvis10k` into MMDetection's working `data` path expected by the upstream config.

From `backend/training/linux_cuda/` on Linux with Docker and NVIDIA Container Toolkit:

```bash
export PVIS_DATA_ROOT=/mnt/solarinspect/pvis10k
export PVDATASET_ROOT=/opt/data/PVDataset
export CHECKPOINT_ROOT=/mnt/solarinspect/checkpoints
export OUTPUT_ROOT=/mnt/solarinspect/runs
docker compose build
docker compose run --rm pvis-segmentation gpu-check
```

Preflight must report the expected Python/PyTorch/MM* versions, at least the declared reference GPU count (currently two), visible device names/memory and `mmcv.ops.nms` import success. Check the dataset mount and crop manifest from inside the container before any training.

## Exact first official training command

After the 12-station audit, crop-preparation report and training readiness gates pass, run with a **new** directory name:

```bash
TRAIN_OUTPUT_DIR=/outputs/pvis10k_mask_rcnn_r50_fpn_official_10ep_v1 \
  docker compose run --rm -e TRAIN_OUTPUT_DIR \
  pvis-segmentation train-mask-rcnn
```

The wrapper invokes the official `mask-rcnn_r50_fpn_1x_pv_panel.py` with two GPUs and writes epoch checkpoints/logs under that output directory. The official config uses original torchvision ResNet-50 pretrained initialization, batch size 8 per GPU and ten epochs; it does not resume a preliminary validation checkpoint. Save the resolved config, data/split manifest hashes, code revision, GPU report, pretrained provenance, command, duration, logs and checkpoint SHA-256 next to the external run artifacts. Select only on the station-disjoint validation split; keep the final nine test sites sealed until the candidate and evaluation settings are frozen.

This command is a handoff, not evidence of execution or a trained model. The current host cannot satisfy preflight.

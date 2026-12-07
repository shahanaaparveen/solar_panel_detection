# Segmentation training environment

## Current host and result

The present host is Windows with Python 3.11.15, PyTorch 2.11.0+cpu, no CUDA runtime/device, Intel Iris Xe graphics, 15.73 GiB RAM, and no normal Linux WSL distribution. `nvidia-smi` is unavailable. The isolated external environment at `D:\SolarInspectTraining\venv` contains `pycocotools` and pytest for data-pipeline checks only. No MMCV, MMEngine, MMDetection, or segmentation checkpoint is installed there. Full segmentation training and inference were not run.

## Upstream reproduction environment

The inspected PVDataset source is commit `dcc12f74240eedfca02ce928e36467e36540873a` (2026-11-06). Its published setup records Linux, Python 3.9.23, PyTorch 2.8.0+cu128, MMDetection 3.2.0, MMCV 2.1.0 with compiled operators, MMEngine 0.10.7, system CUDA Toolkit 12.6 (`nvcc` 12.6.85), and two NVIDIA A800 80 GB GPUs. PyTorch's `cu128` runtime and the system toolkit 12.6 are distinct. Follow the official compatibility matrix; do not substitute `mmcv-lite` for compiled MMCV.

The project supplies configs for Mask R-CNN, HTC without semantic branch, SOLOv2, and Mask2Former. Supervised official training uses the 12 publisher train stations, one PV-panel instance class, 512x512 train crops, and the documented ten-epoch recipe. The official large-image evaluator uses 512 px tiles, stride 448 and its own stitching/NMS policy. This is a reproduction target, not evidence of a local run.

## Reproducible setup and checks

Use a dedicated Linux machine/environment and the exact upstream repo revision/configs. Follow `D:\SolarInspectTraining\repos\PVDataset\docs\SETUP.md` and `docs/BENCHMARK.md`, retain those upstream files and Apache-2.0 notices, and record OS, GPU, driver, toolkit, package lock, config hash, dataset manifest hash, source revision, seeds, and command lines with each run. Do not install this stack into the Solar Inspect application venv.

```bash
nvidia-smi
nvcc --version
python -c "import torch, mmdet, mmcv, mmengine; from mmcv.ops import nms; print(torch.__version__, torch.version.cuda, torch.cuda.is_available()); print(mmdet.__version__, mmcv.__version__, mmengine.__version__)"
python tools/train.py configs/pv-detect/mask-rcnn_r50_fpn_1x_pv_panel.py --work-dir ../outputs/train_mask_rcnn
bash tools/dist_train.sh configs/pv-detect/mask-rcnn_r50_fpn_1x_pv_panel.py 2 --work-dir ../outputs/train_mask_rcnn
```

The single-GPU command is a smoke run only; comparable official execution uses two GPUs and the recorded per-GPU batch configuration. Before final scoring, train all candidate roles under the same declared split and freeze checkpoints/configs. Reproduce training and dependencies from upstream references: [PVDataset SETUP](https://github.com/plzhang1998/PVDataset/blob/main/docs/SETUP.md), [PVDataset BENCHMARK](https://github.com/plzhang1998/PVDataset/blob/main/docs/BENCHMARK.md), and [MMDetection 3.2 installation](https://mmdetection.readthedocs.io/en/v3.2.0/get_started.html).

SAM 3 has a separate framework, Python/PyTorch requirements, model access/license and checkpoint. The inspected PVDataset setup pins source commit `0570b3a5be9c4e694f23d85232fb55f4a6f1f7fc`; source code alone is not a usable model. No SAM 3 environment or weights are present locally.

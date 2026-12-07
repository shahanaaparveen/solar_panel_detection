# Phase 7 GPU training environment

**Status: BLOCKED on this host; no paid GPU was provisioned and no training was run.**

## Rechecked host

- Windows, Intel Core i5-13500H (12 cores / 16 logical CPUs), Intel Iris Xe graphics.
- Training venv PyTorch `2.11.0+cpu`; `torch.cuda.is_available()` is false, CUDA runtime is `None`, device count is zero.
- `nvcc` and `nvidia-smi` are not available.
- A real available checkpoint was inspected: YOLO11n `best.pt` loads as Ultralytics task `detect` (`DetectionModel`, class `pv_panel`), not `segment`. SHA-256: `86e4b98fbce4e07fa3ed59b3f844fa058de1fd253f9655a4db9c96a43e097b97`.

## Official baseline environment

The PVDataset source checkout is pinned locally at `dcc12f74240eedfca02ce928e36467e36540873a`. The upstream setup records Linux, Python 3.9.23, PyTorch 2.8.0+cu128, MMDetection 3.2.0, MMCV 2.1.0 with compiled operators, MMEngine 0.10.7 and system CUDA Toolkit 12.6.85, tested on two NVIDIA A800 GPUs with 80 GB each. Its Mask R-CNN config uses batch size 8 per GPU and the official ten-epoch schedule. These are upstream records, not a locally reproduced environment. [Official setup](https://github.com/plzhang1998/PVDataset/blob/main/docs/SETUP.md) and [official benchmark](https://github.com/plzhang1998/PVDataset/blob/main/docs/BENCHMARK.md).

`backend/training/linux_cuda/` contains a separate CUDA container, core dependency pins, full-MMCV build, GPU preflight, dataset/checkpoint/output mounts and Mask R-CNN wrapper. The Docker image has not been built, CUDA operators have not been imported on a GPU, and its core pins do not constitute a full transitive lock. A full official data root and the `train-crop/<station>` polygon dataset are also not present. Therefore the scaffold is cloud-GPU compatible in intent, not validated or ready to claim a reproduced run.

## Execution gate

Before launching a training job on a compatible Linux host: complete and verify all twelve official training archives; prepare polygon-preserving crops with station lineage; create a station-disjoint validation manifest; supply and record the licensed torchvision ResNet-50 initialization; build the pinned container; pass the two-GPU/MMCV-ops preflight; and set a new external output directory. The official final test stations must remain read-only and outside all tuning. Do not train this workload on the current CPU host.

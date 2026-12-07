# Phase 8 MMDetection readiness

**Status: CONFIGURATION REVIEWED; execution blocked pending full crop audit and compatible Linux/CUDA hardware.** No MMDetection training environment was installed into the FastAPI environment, and no training container build or model run occurred.

## Official sources and revisions

- PVDataset local official checkout: `D:\SolarInspectTraining\repos\PVDataset`, revision `dcc12f74240eedfca02ce928e36467e36540873a`.
- [PVIS-10K benchmark guide](https://github.com/plzhang1998/PVDataset/blob/main/docs/BENCHMARK.md): final supervised fit uses all twelve train stations, fresh original initialization, ten epochs, `epoch_10.pth`, and no validation-loop/checkpoint selection in the final stage. The two-GPU distributed example uses `tools/dist_train.sh`.
- [Official setup guide](https://github.com/plzhang1998/PVDataset/blob/main/docs/SETUP.md): separate preprocessing and MMDetection environments; Linux experiment reference is Python 3.9.23, PyTorch 2.8.0+cu128, MMDetection 3.2.0, MMCV 2.1.0 with compiled operators, MMEngine 0.10.7, system CUDA toolkit 12.6, two A800 80 GB GPUs.

## Configuration inspected

Config: `mmdetection/configs/pv-detect/mask-rcnn_r50_fpn_1x_pv_panel.py` in the pinned PVDataset checkout.

| Setting | Official config value |
|---|---|
| Architecture | Mask R-CNN, ResNet-50 backbone, FPN neck, RPN, Standard RoI head, FCN mask head |
| Categories | 1 (`pv_panel`) in bbox and mask heads |
| Backbone initialization | `torchvision://resnet50`; `load_from=None`, `resume=False` |
| Input pipeline | load image and bbox/mask COCO annotations; resize to 512×512 without keeping aspect ratio; `RandomFlip(prob=0.5)` (MMDetection default direction is horizontal); pack detector inputs |
| Crop shape | 512×512 official precomputed tiles |
| Train loader | batch size 8/GPU; top config sets 4 workers; distributed 2-GPU reference |
| Optimizer | SGD, lr 0.02, momentum 0.9, weight decay 0.0001 |
| LR | 500-iteration linear warmup from factor 0.001; MultiStepLR at epochs 6 and 8, gamma 0.1 |
| Schedule | 10 epochs; official final training uses `epoch_10.pth`; checkpoint every epoch, retain last 3 |
| Validation | Disabled in official fixed final stage (`val_dataloader/evaluator/cfg=None`) |
| Test entry | Base config points to test station 013, but final training does not require its test loader; do not invoke it during training preparation. |

Dataset base config `mmdetection/configs/_base_/datasets/pv_concat_instance.py` sets `data_root='./data/'` and constructs nested `CocoDataset` entries for exactly 009, 010, 012, 016, 017, 018, 019, 020, 021, 029, 033, 034 with station-specific `ann_file` and `data_prefix`. This nested root is resolved when those dataset dictionaries are constructed. The Linux entrypoint links the mounted `PVIS_DATA_ROOT` to `/opt/mmdetection/data`; the training process must run with `/opt/mmdetection` as cwd. Do not assume a CLI override of one top-level `data_root` rewrites nested dataset paths. Before training, dump/inspect the resolved MMEngine config and verify all 12 train datasets point to `/opt/mmdetection/data/train-crop/<station>`.

Official training COCO uses `CocoDataset`, category ID 1 / class name `pv_panel`, polygon `segmentation`, raster-derived positive `area` and `bbox`, `iscrowd`, image IDs and width/height. Source COCO was independently checked and left unchanged. Crop COCO is produced by the official cropper; all twelve crop structures remain under generation and audit, not yet accepted.

## Initialization provenance

The config's `torchvision://resnet50` alias resolves through MMEngine 0.10.7 `torchvision_0.12.json` to the original ImageNet-1K V1 artifact at `https://download.pytorch.org/models/resnet50-0676ba61.pth` (not the newer V2 default). The exact official artifact was downloaded outside Git to `D:\SolarInspectTraining\checkpoints\resnet50-0676ba61.pth`, size 102,530,333 bytes, SHA-256 `0676ba61b6795bbe1773cffd859882e5e297624d384b6993f7c9e683e722fb8a`. Its [external provenance manifest](D:/SolarInspectTraining/checkpoints/resnet50-0676ba61.manifest.json) records URL, resolver, size and hash. TorchVision/PyTorch setup reference is 0.23.0 / 2.8.0+cu128. This is initialization provenance only; no checkpoint was loaded for Solar Inspect or used in training. Record the actual checkpoint load log at a future run. Do not substitute the V2 ResNet-50 weights or YOLO checkpoint without documenting a changed experiment.

## Preparation and blocking items

`backend/training/linux_cuda/` contains a separate CUDA 12.6.3 toolkit + Python 3.9.23 scaffold, pinned PyTorch 2.8.0+cu128 / torchvision 0.23.0+cu128 / MMEngine 0.10.7 / pycocotools 2.0.10, MMDetection tag v3.2.0, and MMCV tag v2.1.0 compiled from source with `MMCV_WITH_OPS=1`; preflight imports `mmcv.ops.nms`. **The CUDA build pair is not verified:** the upstream PVIS setup records system `nvcc` 12.6.85 alongside PyTorch `+cu128` (CUDA 12.8), while [MMDetection 3.2.0 installation guidance](https://mmdetection.readthedocs.io/en/v3.2.0/get_started.html) says a full toolkit used to compile MMCV should match PyTorch's CUDA version. PyTorch's [versioned wheel instructions](https://pytorch.org/get-started/previous-versions/) pair torch 2.8.0 with torchvision 0.23.0 and list CUDA 12.8 wheels. Resolve this on the compatible Linux host by building and testing the official reference pair or aligning the toolkit to CUDA 12.8 and recording the deviation before training. Do not call the current image validated until MMCV compilation and operator import pass. The requirements file is not a full transitive lock. No paid compute was provisioned.

Do not train until all twelve official crop stations complete, per-station and global file/COCO/geometry/lineage audits pass, the crop hash manifest exists, and the expected dataset paths are verified inside the environment. Hardware is currently CPU-only, so the GPU build/preflight and training remain blocked.

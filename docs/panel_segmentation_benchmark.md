# Panel instance-segmentation benchmark

## Official baselines and controls

The PVIS-10K authors provide MMDetection 3.2.0 configurations for Mask R-CNN, HTC without its semantic branch, SOLOv2 and Mask2Former. Their released supervised recipe trains each model for ten epochs from its configured pretrained initialization and uses 512 px tiles with stride 448 for large-image evaluation. The authors' benchmark used two NVIDIA A800 GPUs and Linux; official training checkpoints are not distributed. See the [official benchmark](https://github.com/plzhang1998/PVDataset/blob/main/docs/BENCHMARK.md), [source code/configs](https://github.com/plzhang1998/PVDataset), and [data release contract](https://github.com/plzhang1998/PVDataset/blob/main/docs/data_release/README.md).

## Local experiment status

No Mask R-CNN, HTC, SOLOv2 or Mask2Former checkpoint has been trained or evaluated here. The current host reports CPU-only PyTorch 2.11.0 and Intel Iris Xe graphics; CUDA is unavailable. MMCV, MMEngine and MMDetection are not installed in the current training environment. Official configs specify batch size 8/GPU for Mask R-CNN and related models; Mask2Former uses a separate large-scale-jitter schedule. The official environment is Linux, CUDA and a compatible MMCV build. This Windows CPU host is not equivalent to the official benchmark environment.

The only extant checkpoint is the YOLO11n box pilot. It is not a segmentation checkpoint. All nine reserved official test archives are now verified and sealed; no test predictions have been produced. Model experiments must use only station-disjoint training/validation data until model and settings are frozen.

## Benchmark acceptance table

| Model | Config | Checkpoint | Mask metrics | Status |
|---|---|---|---|---|
| Mask R-CNN | Official PVIS config | Not trained | None | Blocked: compatible Linux/CUDA/MMCV environment and compute |
| HTC, no semantic branch | Official PVIS config | Not trained | None | Blocked: compatible Linux/CUDA/MMCV environment and compute |
| SOLOv2 | Official PVIS config | Not trained | None | Blocked: compatible Linux/CUDA/MMCV environment and compute |
| Mask2Former | Official PVIS config | Not trained | None | Blocked: compatible Linux/CUDA/MMCV environment and compute |
| YOLO11n pilot | Local box conversion | Present, SHA in evaluation protocol | Not applicable | Box diagnostic only; not a segmentation benchmark |

Do not report model ranking or production readiness until identical station splits, source polygons, frozen evaluation settings and independent labeled test results exist for all compared models.

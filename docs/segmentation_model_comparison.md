# Segmentation model comparison (Phase 5)

## Results

No segmentation candidate was trained or evaluated in this workspace. Accuracy, ranking, readiness, and a claim of 80% performance are **not available**. The existing YOLO11n checkpoint is box-only and is not a segmentation model.

| Candidate | Official config | Checkpoint / independent mask metrics | Phase 5 status |
|---|---|---|---|
| Mask R-CNN R50 FPN | `mask-rcnn_r50_fpn_1x_pv_panel.py` | None | Blocked: compatible CUDA/MMCV environment and trained checkpoint |
| HTC without semantic branch | `htc-without-semantic_r50_fpn_1x_pv_panel.py` | None | Blocked: compatible CUDA/MMCV environment and trained checkpoint |
| SOLOv2 R50 FPN | `solov2_r50_fpn_1x_pv_panel.py` | None | Blocked: compatible CUDA/MMCV environment and trained checkpoint |
| Mask2Former R50 | `mask2former_r50_8xb2-lsj-50e_pv_panel.py` | None | Blocked: compatible CUDA/MMCV environment and trained checkpoint |
| SAM 3 | Separate official framework | No accessible checkpoint or independent mask metrics | Blocked: checkpoint access/license and compatible environment |

Model configs, schedules and environment are described in `segmentation_training_environment.md` and upstream benchmark materials. A comparison must report per-station and aggregate instance metrics, boundary/pixel metrics, latency and memory under identical preprocessing, tile stitching, NMS, and frozen thresholds. It must use the untouched final nine stations exactly once. The currently downloaded ranges are incomplete and are not evaluation data.

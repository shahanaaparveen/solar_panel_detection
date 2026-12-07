# Phase 8 training run report

**Status: BLOCKED; no training run has been launched.** Twelve training archives, source annotations and images have passed audit. Full official crop generation is currently running; this host has no CUDA GPU. No checkpoint, epoch log, inference output, validation metric or model accuracy is claimed.

## Official baseline inspected

Upstream config: `PVDataset/mmdetection/configs/pv-detect/mask-rcnn_r50_fpn_1x_pv_panel.py`, based on the upstream Mask R-CNN R50-FPN and 1x schedule configs. It defines one class (`pv_panel`), ResNet-50 backbone with FPN, RPN, ROI box head and FCN mask head; 512×512 training crops, batch size 8 per GPU, 4 workers in the model config, SGD (lr 0.02, momentum 0.9, weight decay 0.0001), 500-iteration linear warmup and epoch milestones 6/8, with ten epochs. It initializes from torchvision ResNet-50 and explicitly sets `load_from=None`, `resume=False`; official final training uses all twelve training stations and selects `epoch_10.pth` without validation-loop or training-AP selection.

The upstream setup records two A800 80 GB GPUs. The official config is a reference that must be run from a compatible installed MMDetection v3.2.0 tree with the dataset config pointing to verified data and its crop layout. The official repository/license notices and exact pretrained weight source/revision/hash still need to be captured. A preliminary validation experiment must use fresh initialization and the station-disjoint manifest; after the schedule is selected, the official final fit starts afresh on all twelve stations.

## Run record

| Field | Value |
|---|---|
| Run ID / timestamp | None; no run |
| Config/code revision | Upstream config inspected; execution not performed |
| Dataset manifest hash | Source manifest: `D:\SolarInspectTraining\reports\phase8_training_station_manifest_final.json`; crop manifest awaits full crop audit |
| Station split | Provisional manifest in `phase8_split_manifest.md` |
| Framework/GPU | Not installed/verified in Linux CUDA environment |
| Command / duration / epoch logs | Not executed |
| Checkpoint / SHA-256 | None |
| Validation metrics | None |


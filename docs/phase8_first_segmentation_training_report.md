# Phase 8 first segmentation training run

**Status: BLOCKED; no training run exists.** This report is a run ledger, not a claim that configuration or documentation equals training.

| Run evidence | Actual value |
|---|---|
| Run ID / start | None |
| Dataset/crop lineage manifest SHA-256 | Not available; full crop generation and audit are incomplete |
| Configuration file | PVDataset `mask-rcnn_r50_fpn_1x_pv_panel.py`, pinned repo revision `dcc12f74240eedfca02ce928e36467e36540873a` |
| Resolved config SHA-256 | Not recorded; must hash the resolved config at run time |
| Pretrained initialization | Exact ImageNet-1K V1 artifact downloaded outside Git; 102,530,333 bytes; SHA-256 `0676ba61b6795bbe1773cffd859882e5e297624d384b6993f7c9e683e722fb8a`; not loaded in a training run |
| Runtime / versions | Linux CUDA environment not built or verified |
| GPU identity/memory | None available on current Intel Iris Xe CPU-only host |
| Command / logs / duration | Not executed |
| Epochs / losses | None |
| Checkpoint / size / SHA-256 | None |
| Validation metrics | None |

## First official run command

After all crop and lineage audits pass and the GPU preflight succeeds on compatible Linux hardware, mount the verified dataset root at `/data/pvis10k`, PVDataset checkout at `/opt/PVDataset`, and a fresh writable output root at `/outputs`. The repository entrypoint links the dataset root to `/opt/mmdetection/data`; inspect the resolved config before training to ensure nested dataset roots see all 12 train crop folders.

From a shell with `PVIS_DATA_ROOT`, `PVDATASET_ROOT`, `CHECKPOINT_ROOT`, and `OUTPUT_ROOT` set to external paths:

```bash
docker compose -f backend/training/linux_cuda/docker-compose.yml build
docker compose -f backend/training/linux_cuda/docker-compose.yml run --rm pvis-segmentation gpu-check
TRAIN_OUTPUT_DIR=/outputs/pvis10k_mask_rcnn_r50_fpn_official_10ep_v1 \
  docker compose -f backend/training/linux_cuda/docker-compose.yml run --rm \
  -e TRAIN_OUTPUT_DIR pvis-segmentation train-mask-rcnn
```

This wrapper preflights at least two GPUs and `mmcv.ops.nms`, requires the official config and crop root, then invokes `tools/dist_train.sh` with two GPUs. The config's official final protocol is fresh initialization, all 12 train stations, ten epochs, and `epoch_10.pth`; there is no validation loop in that fixed final run. Save the command, environment/preflight JSON, resolved config, source/crop manifest hashes, initial weights URL and hash, epoch logs, checkpoint hash and run metadata next to the external output. It is not safe to run until the crop manifest and model environment are complete.

No CPU training was attempted; no paid GPU resource was provisioned. Continue the independent station-disjoint validation experiment separately before the official all-twelve final fit. No accuracy target has been claimed.

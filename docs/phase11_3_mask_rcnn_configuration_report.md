# Phase 11.3 Mask R-CNN configuration report

## Official recipe

PVDataset revision `dcc12f74240eedfca02ce928e36467e36540873a`; config `mmdetection/configs/pv-detect/mask-rcnn_r50_fpn_1x_pv_panel.py`; SHA-256 `3776a1b9f889841a3edac452eb601e94cc3455633a65dac5495cfef69edd9238`. It defines Mask R-CNN with ResNet-50/FPN, RPN, one `pv_panel` class, COCO polygon masks, official 512×512 tiles, batch 8/GPU, SGD 0.02 / momentum 0.9 / weight decay 0.0001, ten epochs, linear warmup and LR milestones at 6/8. The final official fit is all twelve training stations without a validation or test loop. The pinned upstream files are mounted read-only and not modified.

The dataset base config constructs twelve nested `CocoDataset` paths using `./data/`. `prepare_official_config.py` derives a new config, rewrites/validates all twelve train roots, disables val/test loaders and evaluators, pins local initialization, and writes source/config/initialization hashes to a fresh run directory. Its transformation unit test passes with a mocked MMEngine API; the derived file has not been loaded by real MMEngine and no dataloader has been instantiated.

## Pretrained initialization verification

Actual external file: `D:\SolarInspectTraining\checkpoints\resnet50-0676ba61.pth`; size 102,530,333 bytes; recomputed SHA-256 `0676ba61b6795bbe1773cffd859882e5e297624d384b6993f7c9e683e722fb8a`. This matches the external provenance manifest and upstream ImageNet-1K V1 URL `https://download.pytorch.org/models/resnet50-0676ba61.pth`, resolved by MMEngine 0.10.7 alias `torchvision://resnet50`.

The file was parsed using the separate CPU PyTorch venv with `torch.load(..., weights_only=True, map_location='cpu')`. It is a 267-tensor plain state dictionary; observed shapes include `conv1.weight (64,3,7,7)`, `layer4.2.conv3.weight (2048,512,1,1)`, `fc.weight (1000,2048)` and `fc.bias (1000,)`, consistent with ImageNet ResNet-50 classification initialization. It is not a trained Solar Inspect segmentation model. No YOLO checkpoint is used.

Static config and checkpoint validation passed. Runtime MMEngine/MMDetection/MMCV compatibility remains unverified on this host; CUDA/MMCV build and training remain blocked. The current Docker scaffold's CUDA 12.6 compiler and cu128 PyTorch need compatible-host build/operator verification before a run.

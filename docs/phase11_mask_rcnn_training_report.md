# Phase 11 Mask R-CNN Training Report

**Status: NOT STARTED.** This report records config inspection; it does not claim a training run.

The official config is `mmdetection/configs/pv-detect/mask-rcnn_r50_fpn_1x_pv_panel.py` in PVDataset revision `dcc12f74240eedfca02ce928e36467e36540873a`.

- SHA-256: `3776a1b9f889841a3edac452eb601e94cc3455633a65dac5495cfef69edd9238`.
- Architecture: Mask R-CNN, ResNet-50 backbone, FPN, RPN, StandardRoIHead, FCN mask head.
- Classes: one class, `pv_panel` (`num_classes=1` for bbox and mask heads).
- Initialization: official config's `torchvision://resnet50`; `load_from=None`, `resume=False`.
- Crop inputs: 512×512 training windows from official crop pipeline; RGB mean/std in config, BGR-to-RGB enabled.
- Training loader: batch size 8; 4 config-local workers; final dataset base uses batch size 8 and 8 workers.
- Optimizer: SGD, LR 0.02, momentum 0.9, weight decay 0.0001; linear warm-up then MultiStepLR milestones 6 and 8, gamma 0.1.
- Schedule: 10 epochs; validation disabled in the final fixed-epoch config; final file intended as `epoch_10.pth`.
- Final fit: all 12 official training stations. Never use held-out test stations for training or threshold tuning.

No compatible GPU is present, no MMDetection training environment is verified, the crop dataset is incomplete, and no pretrained initialization has been materialized/verified in a compatible runner. Consequently there is no command execution, epoch log, checkpoint, checkpoint size/hash, or training duration to report. The existing YOLO weights are bbox detectors and are not used as segmentation initialization.

The official setup requires a separate Linux environment and MMCV compiled against selected PyTorch/CUDA; details are in [the environment report](phase11_gpu_environment_report.md). A training run may be called complete only after all ten epochs finish and a loadable `epoch_10.pth` plus config/dataset/split hashes are recorded outside Git.

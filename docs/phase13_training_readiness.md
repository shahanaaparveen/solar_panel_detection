# Phase 13 training readiness

Readiness is BLOCKED. Phase 12 records no trained checkpoint, no epoch run, no independent validation predictions and no validation metrics. The ResNet-50 ImageNet initializer (`0676ba61b6795bbe1773cffd859882e5e297624d384b6993f7c9e683e722fb8a`) is initialization only and must not be deployed as a detector. The official upstream Mask R-CNN configuration hash recorded in Phase 12 is `3776a1b9f889841a3edac452eb601e94cc3455633a65dac5495cfef69edd9238`; its static schedule is 10 epochs, one `pv_panel` class, 512 crops, SGD, 8 images/GPU, milestones 6/8, and a final fit across 12 train stations.

Before a preliminary validation run, finish crop generation/certification and reserve a station-disjoint training/validation split from the twelve train stations. Keep preliminary checkpoint, manifest and validation outputs separate. Only then reinitialize from the original initializer for the official final fit on all twelve certified training stations. The final fit is not independent validation. Keep the nine test stations sealed until the independent evaluation plan is approved and the final checkpoint is frozen.

Preflight commands (Linux/CUDA handoff only):

```bash
python backend/training/linux_cuda/scripts/verify_gpu.py
python backend/training/prepare_official_config.py --help
bash backend/training/linux_cuda/scripts/train_official.sh --help
```

These commands are preparation references; this phase did not execute training. Dataset certification, actual GPU compatibility, trained checkpoint, genuine inference and independent accuracy remain blocked.

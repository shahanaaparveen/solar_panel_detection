# Phase 11.4 training readiness

**Dataset readiness: BLOCKED. Model readiness: BLOCKED.**

The official PVIS-10K `mask-rcnn_r50_fpn_1x_pv_panel.py` configuration has been statically reviewed and the root-rewrite/pretrained-initialization helper was unit-tested with a mocked MMEngine environment. It targets all twelve training stations, COCO polygon annotations, one panel category, and the verified ImageNet ResNet-50 initialization file. The exact initializer SHA-256 is `0676ba61b6795bbe1773cffd859882e5e297624d384b6993f7c9e683e722fb8a`; it is a backbone initialization, not a Solar Inspect trained checkpoint.

The source split remains station-disjoint and the frozen manifest hash is verified. However, only stations 009/010 are fully generated and audited. Real MMDetection/MMCV dataloader validation has not run; the local training venv is CPU-only (PyTorch 2.11.0+cpu, CUDA unavailable), with MMEngine/MMDetection/MMCV absent. No full CPU training was attempted, no paid compute was provisioned, no trained checkpoint exists, and no genuine validation predictions or accuracy claim exist.

Use the prepared Linux/CUDA scaffold after all station outputs and lineage are certified. Before training, validate compatible CUDA/PyTorch/MMCV/MMDetection versions on that host, load the exact local initializer, run a one-batch dataloader/config smoke test, and use a fresh output directory. Do not begin a full training run until the dataset gates pass and the compatible GPU environment is available. See [`phase11_3_mask_rcnn_configuration_report.md`](phase11_3_mask_rcnn_configuration_report.md) and [`phase11_3_gpu_training_handoff.md`](phase11_3_gpu_training_handoff.md).

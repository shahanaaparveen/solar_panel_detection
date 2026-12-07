# Phase 11 Large-Image Inference

**Status: IMPLEMENTATION EXISTS; model validation BLOCKED.** The upstream PVDataset `mmdetection/tools/big_image_inference_eval.py` was inspected at revision `dcc12f74240eedfca02ce928e36467e36540873a` (SHA-256 `7274ae9e8d7861b709afce4421b0d196ba5391e1b0e1101acfecfe3929a02a9c`). It implements full-resolution tiled inference and stitched-mask postprocessing; no inference was run because there is no Mask R-CNN checkpoint.

Benchmark starting settings from the task and upstream code: patch 512, stride 448, shared-region mask IoU 0.20, final bbox NMS IoU 0.50, containment threshold 0.50, and COCO maxDets 5000. The tool also exposes mask NMS and score thresholds; choose them only on the frozen development validation split. The upstream function default `containment_thr=0.0` differs from the CLI default 0.5, so invoke the CLI with explicit parameters and store them with every output.

Before use, test original-frame coordinate conversion and overlaps at each tile edge on validation imagery. Save each changed configuration to a new output directory to avoid stale evaluator cache reuse. Check panel splits/merges, seams, duplicate suppression, polygon validity, and exact image dimensions. Test-set results stay sealed until the model and all parameters freeze.

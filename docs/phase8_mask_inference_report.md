# Phase 8 mask inference report

**Status: BLOCKED; no genuine masks generated.** There is no trained segmentation checkpoint to load. The available YOLO11n artifact is a detection-only model and cannot supply instance masks. No predicted overlay, polygon or performance result is represented as real.

The upstream PVIS evaluator defaults to 512 px tiles, stride 448, shared-region mask IoU 0.20, final bbox NMS IoU 0.50, containment threshold 0.50, COCO `maxDets=5000`, and patch batch size 27. These are benchmark reference settings, not production-optimal settings. Any memory-driven change, TTA, mask stitching, or threshold tuning must be recorded as a new configuration and use validation stations only.

After checkpoint creation, run validation inference to a new external output directory. Check adjacent-module separation, boundary restoration, component geometry, tile-to-source coordinate transforms, duplicate merging, memory and latency. Preserve a lineage record from each prediction to model/version/checkpoint hash, source image, tile offset, class ID/name, score, bbox, mask, polygon components, dimensions and coordinate convention. No inference command has been executed for Phase 8.

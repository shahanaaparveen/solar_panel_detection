# Tiled inference comparison

The PVIS-10K reference large-image evaluator uses 512 × 512 tiles, stride 448 (64 px overlap), shared-region mask-IoU stitch threshold 0.20, then bbox NMS threshold 0.50 and containment threshold 0.50, with COCO maxDets 5000. Its published patch batch is 27 on the authors' large GPU environment. These settings are the reproducibility baseline, not a measured Solar Inspect result. See the [official benchmark instructions](https://github.com/plzhang1998/PVDataset/blob/main/docs/BENCHMARK.md).

No tiled-vs-full-frame experiment has been run in this checkout. The YOLO pilot was evaluated by its current full-image pipeline at 896 px on CPU; it is not directly comparable to the official mask-stitching benchmark. The current host has no CUDA and no MMDetection/MMCV install, so the official mask tile inference cannot execute in the recorded environment.

For any future comparison, use the same held-out validation station, freeze model weights, report tile size/stride, edge-padding, tile-to-source coordinate transforms, mask merge and NMS rules, threshold, latency and memory. Select settings only on official train-partition validation station(s). Never use diagnostic station 024 or any final test station to tune tile parameters. A tile smoke test is not a benchmark result.

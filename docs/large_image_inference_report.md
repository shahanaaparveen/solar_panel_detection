# Large-image inference audit

## Reproduced upstream settings

At PVDataset commit `dcc12f74240eedfca02ce928e36467e36540873a`, `mmdetection/tools/big_image_inference_eval.py` slices images into 512x512 patches with stride 448 (nominal 64 px overlap), maps detections and masks back to source coordinates, merges cross-boundary masks using the official overlap and shared-region mask criteria, then applies evaluator defaults. The checked benchmark documentation records shared-region mask IoU 0.20, final bbox NMS threshold 0.50, containment threshold 0.50, COCO `maxDets=5000`, and patch batch 27. Official edge merging is one-to-one boundary pairing; do not replace it with bbox-only merging when reproducing the benchmark. The separate GeoJSON tool defaults to mask NMS, so pass `--nms-type bbox` for evaluator parity.

The official `_sliding_offsets` implementation appends a final edge-aligned crop after `range(0, length - patch_size, stride)`. This is the authoritative upstream rule. It can produce very close final offsets for unusual side lengths (for example 961 px yields starts 0, 448 and 449); inspect tile coverage/duplicates if adapting it to arbitrary image sizes. Do not silently alter this behavior in a claimed reproduction.

## Local verification and limitations

The new polygon helper's coordinate transform and seam-clipping tests pass (12 passed, 1 warning in the separate training venv). They validate geometry operations only; no end-to-end tiled model inference, full-frame comparison, overlap sweep, tile-size ablation, latency or memory benchmark was run. No segmentation checkpoint or compatible CUDA/MMDetection environment is installed. The current pilot box detector's separate 1024 px tiler is not an equivalent implementation and is not used as mask benchmark evidence.

The upstream script's `TEST_SETS` includes all ten official test stations, including diagnostic station 024, and its documented selector is an explicit edit to `TEST_SETS`. A final nine-station run must use a reviewed copy/configuration that removes 024, writes to a fresh output directory, and records its exact diff/hash. Do not aggregate partial runs or outputs produced with different settings.

References: [upstream large-image evaluator](https://github.com/plzhang1998/PVDataset/blob/main/mmdetection/tools/big_image_inference_eval.py) and [benchmark protocol](https://github.com/plzhang1998/PVDataset/blob/main/docs/BENCHMARK.md).

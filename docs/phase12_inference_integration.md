# Phase 12 Solar Inspect inference integration

**Genuine Mask R-CNN integration status: BLOCKED.** The repository has instance-geometry and persistence plumbing, but its current panel model adapter is Ultralytics-based; a genuine MMDetection checkpoint cannot be loaded by the current model registry.

## Current code path inspected

- `backend/vision/config.py` configures `panel_detection` as `backend/models/panel_detection.pt` with task `detect`; separate RGB and thermal defect roles use their own weight paths.
- `backend/vision/models/model_registry.py` imports `ultralytics.YOLO` and calls its model loader. It does not load an MMDetection config/checkpoint pair.
- `backend/vision/inference/base_detector.py` calls `.predict()` and consumes YOLO-style `result.boxes` plus optional `result.masks.data`/`result.masks.xy`; converted instance geometry feeds the Phase 6 mapping contract.
- `backend/vision/inference/panel_detector.py` builds panel records from bbox/mask geometry and maps rows/columns.
- `backend/vision/inference/job_processor.py` records role/run/model/checkpoint hash with project/job/image IDs and persists panel, detection and model-run documents through MongoDB collections.

The expected `panel_detection.pt`, `rgb_defects.pt` and `thermal_defects.pt` files are absent; the thermal role has a manifest JSON but no weight file. No Mask R-CNN `.pth` training checkpoint or genuine prediction artifact exists. The installed app stack has no MMDetection dependency, by design; do not add training dependencies to FastAPI. Consequently no real Mask R-CNN result has reached mapping, MongoDB, or a report, and none of the three model roles has deployable weights.

## Required implementation before claiming integration

Add and validate an MMDetection adapter in the separate compatible inference environment (or a separately deployed inference service). Convert `DetDataSample.pred_instances` bboxes, scores, labels and masks into the existing normalized detection/geometry contract; retain checkpoint hash, model version, image/project/job IDs and mask polygons. Then verify adjacent-instance separation, tile stitching, original-image coordinates, MongoDB job isolation, report persistence, and frontend rendering against predictions produced by the trained checkpoint. Keep the model EXPERIMENTAL until independent validation. This phase did not fabricate adapter output or alter application behavior without a checkpoint/runtime to validate it.

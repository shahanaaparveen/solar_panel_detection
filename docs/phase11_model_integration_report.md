# Phase 11 Model Integration Report

**Status: NOT INTEGRATED — no trained Mask R-CNN checkpoint is available.** The existing backend model registry loads Ultralytics YOLO checkpoints and the current panel path accepts detection masks/geometry when provided, but this does not itself load an MMDetection checkpoint. No role setting was changed and no invented model artifact or predictions were installed.

Integration contract for the first genuine model:

1. Add a separate MMDetection 3.2.0 adapter in the isolated model environment; load a frozen config/checkpoint pair and verify checkpoint SHA-256.
2. Convert each `pred_instances` item to class ID/name, score, XYXY box and binary instance mask; reject empty/invalid masks and clip all geometry to the source frame.
3. Convert masks to the Phase 6 multi-polygon geometry schema while retaining holes/components where supported; verify bbox equals the mask envelope within an explicit tolerance.
4. Preserve project ID, job ID, image ID, model version/hash, source-frame dimensions, preprocessing, per-image timing and validation status through inference, mapping, Mongo records and UI.
5. Mark this panel model `EXPERIMENTAL` until validation is reviewed, then `VALIDATION_PASSED` only under the defined independent evaluation gate. Do not mark the other RGB-defect or thermal roles ready.

Required integration sequence: real upload → checkpoint-backed inference → mask conversion → geometry validation → row/column mapping → Mongo persistence → browser overlay → reload/job-isolation check. This sequence has not been executed with genuine Mask R-CNN output.

# Phase 11 Segmentation Validation

**Status: BLOCKED — no trained Mask R-CNN checkpoint exists.** No predicted masks, overlays, validation metrics, inference timings, or station-level scores were generated in Phase 11. No synthetic output was substituted.

The available `pvis10k_panel_cpu_v1` and `pvis10k_panel_896_cpu_v1` `.pt` files are Ultralytics detection checkpoints, not instance-segmentation checkpoints. The ResNet-50 `.pth` file is an initialization artifact, not a trained PV model. None is loaded as a Mask R-CNN prediction model.

Once training exists, run inference only on frozen development validation data first. Export original image, ground-truth polygons, predicted masks/boxes/confidence, false positives and false negatives. Verify nonempty masks, mask/box alignment, source-frame coordinates, adjacent-instance separation and small-panel recall. Report per-station box AP50/AP50:0.95, mask AP50/AP50:0.95, mask IoU, Dice, precision/recall/F1, loading/inference time and memory. Do not inspect the nine official test stations until weights and postprocessing settings are frozen.
